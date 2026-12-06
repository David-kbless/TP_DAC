#!/usr/bin/env bash
# Étude du passage à l'échelle du service Produit, sur une seule machine.
#
#   bash run.sh check         vérifier les prérequis et afficher le plan + la durée
#   bash run.sh calibrate     N fixe, charge variable : choisir USERS (qui sature 1 instance)
#   bash run.sh campaign      charge fixe USERS, N = INSTANCES, REPEATS essais par N
#   bash run.sh add DIR N [K] ajouter K essais à N instances dans une campagne existante
#   bash run.sh analyse DIR   (re)calculer statistiques et figures (exclusions : DIR/exclude.txt)
#   bash run.sh stop          arrêter toutes les unités tpscale-* restées actives

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=config.sh
CONFIG="${CONFIG:-$HERE/config.sh}"
source "$CONFIG"
PY=(python3 "$HERE/scaling.py")
MODE="${1:-}"

log() {
    local line="[$(date +%T)] $*"
    echo "$line" >&2
    if [ -n "${CAMPAIGN:-}" ]; then echo "$line" >>"$CAMPAIGN/campaign.log"; fi
}
die() { log "ERREUR : $*"; exit 1; }
port_busy() { ss -ltnH "sport = :$1" | grep -q .; }
now_ms() { date +%s%3N; }

stop_units() {  # $1 = motif d'unités
    systemctl --user stop "$1" 2>/dev/null || true
    systemctl --user reset-failed "$1" 2>/dev/null || true
}

cleanup() {
    log "Arrêt des unités tpscale-*"
    stop_units 'tpscale-prod-*'
    stop_units 'tpscale-lb.service'
    stop_units 'tpscale-eureka.service'
}

start_unit() {  # start_unit NOM LOG [props systemd...] -- commande...
    local name="$1" logf="$2"; shift 2
    local props=()
    while [ "$1" != "--" ]; do props+=(-p "$1"); shift; done
    shift
    systemd-run --user --quiet --collect --unit="$name" \
        -p CPUAccounting=yes -p MemoryAccounting=yes "${props[@]}" \
        -p "StandardOutput=append:$logf" -p "StandardError=append:$logf" "$@"
}

wait_http() {  # wait_http URL MOTIF UNITE LOG TIMEOUT
    local url="$1" pat="$2" unit="$3" logf="$4" t="$5" i
    for ((i = 0; i < t; i++)); do
        if curl -s --max-time 2 "$url" 2>/dev/null | grep -q "$pat"; then return 0; fi
        if ! systemctl --user is-active --quiet "$unit"; then
            tail -n 30 "$logf" >&2
            die "$unit s'est arrêté (journal : $logf)"
        fi
        sleep 1
    done
    die "$url ne répond pas après $t s (journal : $logf)"
}

# ---------------------------------------------------------------- infrastructure
infra_up() {
    for p in 8761 "$LB_PORT" "${PRODUCT_PORTS[@]}"; do
        port_busy "$p" && die "port $p déjà occupé : arrête d'abord tes Eureka / LB / Produit lancés à la main (ou 'bash run.sh stop')"
    done
    mkdir -p "$CAMPAIGN/logs"
    log "Démarrage d'Eureka"
    # Cache de lecture désactivé : le LB voit plus vite les arrivées/départs d'instances.
    start_unit tpscale-eureka "$CAMPAIGN/logs/eureka.log" ${SERVICES_CPUS:+AllowedCPUs=$SERVICES_CPUS} -- \
        "$JAVA" -Xmx256m -jar "$EUREKA_JAR" --eureka.server.use-read-only-response-cache=false
    wait_http http://localhost:8761/eureka/apps applications tpscale-eureka.service "$CAMPAIGN/logs/eureka.log" 120

    log "Démarrage de produit-lb (port $LB_PORT)"
    start_unit tpscale-lb "$CAMPAIGN/logs/lb.log" \
        ${LB_CPU_QUOTA:+CPUQuota=$LB_CPU_QUOTA} ${SERVICES_CPUS:+AllowedCPUs=$SERVICES_CPUS} -- \
        "$JAVA" -Xmx512m -jar "$LB_JAR" --server.port="$LB_PORT"
    wait_http "http://localhost:$LB_PORT/actuator/health" UP tpscale-lb.service "$CAMPAIGN/logs/lb.log" 120
}

products_down() {
    stop_units 'tpscale-prod-*'
    local p i
    for p in "${PRODUCT_PORTS[@]}"; do
        for ((i = 0; i < 30; i++)); do port_busy "$p" || break; sleep 1; done
    done
}

products_up() {  # products_up N DOSSIER_LOGS
    local n="$1" logs="$2" i p
    products_down
    for ((i = 0; i < n; i++)); do
        p="${PRODUCT_PORTS[$i]}"
        # shellcheck disable=SC2086
        start_unit "tpscale-prod-$p" "$logs/produit-$p.log" \
            "CPUQuota=$PRODUCT_CPU_QUOTA" "MemoryMax=$PRODUCT_MEM_MAX" MemorySwapMax=0 \
            "WorkingDirectory=$ROOT/produit-service" \
            ${SERVICES_CPUS:+AllowedCPUs=$SERVICES_CPUS} -- \
            "$JAVA" $PRODUCT_JVM_OPTS -jar "$PRODUCT_JAR" \
            --server.port="$p" --spring.jpa.show-sql=false
    done
    for ((i = 0; i < n; i++)); do
        p="${PRODUCT_PORTS[$i]}"
        wait_http "http://localhost:$p/actuator/health" UP "tpscale-prod-$p.service" "$logs/produit-$p.log" 180
    done
}

wait_discovery() {  # attendre que le LB serve EXACTEMENT les N instances attendues
    local n="$1" expected got codes ok=0 k i t0
    expected="$(printf '%s\n' "${PRODUCT_PORTS[@]:0:$n}" | sort -n | tr '\n' ' ')"
    k=$((n * 4 > 12 ? n * 4 : 12))
    t0=$(date +%s)
    while :; do
        local out=""
        for ((i = 0; i < k; i++)); do
            out+="$(curl -s -o /dev/null --max-time 2 -w '%{http_code} %header{x-instance-port}' \
                "http://localhost:$LB_PORT/produits" 2>/dev/null || echo '000 -')"$'\n'
        done
        codes="$(awk 'NF{print $1}' <<<"$out" | sort -u | tr '\n' ' ')"
        got="$(awk 'NF{print $2}' <<<"$out" | sort -un | tr '\n' ' ')"
        if [ "$codes" = "200 " ] && [ "$got" = "$expected" ]; then ok=$((ok + 1)); else ok=0; fi
        [ "$ok" -ge 3 ] && { log "LB : instances vues = $got"; return 0; }
        (($(date +%s) - t0 > DISCOVERY_TIMEOUT)) && die "le LB ne sert pas [$expected] (codes: $codes ports: $got)"
        sleep 1
    done
}

run_jmeter() {  # run_jmeter UNITE USERS RAMP DUREE PREFIXE
    local unit="$1" users="$2" ramp="$3" dur="$4" pre="$5"
    systemd-run --user --scope --quiet --unit="$unit" -p CPUAccounting=yes \
        ${JMETER_CPUS:+-p AllowedCPUs=$JMETER_CPUS} \
        env JVM_ARGS="$JMETER_JVM_ARGS" "$JMETER" -n -t "$PLAN" \
        -Jusers="$users" -Jramp="$ramp" -Jduration="$dur" \
        -Jjmeter.save.saveservice.output_format=csv \
        -Jjmeter.save.saveservice.print_field_names=true \
        -l "$pre.jtl" -j "$pre.log" >"$pre.out" 2>&1
}

warmup() {  # warmup UNITE USERS DOSSIER : tranches jusqu'à stabilisation du débit
    local junit="$1" users="$2" d="$3" k prev="" rate stable=0
    WARMUP_RATES=""
    for ((k = 1; k <= WARMUP_MAX_STEPS; k++)); do
        run_jmeter "$junit-warmup$k" "$users" "$RAMP" "$WARMUP_STEP" "$d/warmup-$k"
        rate=$("${PY[@]}" rate "$d/warmup-$k.jtl" --skip "$RAMP")
        WARMUP_RATES+="${WARMUP_RATES:+, }$rate"
        if [ -n "$prev" ] && python3 -c "import sys; p,r,t=map(float,sys.argv[1:]); sys.exit(0 if p>0 and abs(r-p)/p*100<t else 1)" "$prev" "$rate" "$WARMUP_TOL"; then
            stable=1
        else
            stable=0
        fi
        log "Échauffement tranche $k : $rate req/s"
        if ((stable && k >= WARMUP_MIN_STEPS)); then return 0; fi
        prev="$rate"
    done
    log "ATTENTION : débit non stabilisé après $WARMUP_MAX_STEPS tranches (noté dans meta.json)"
}

trial() {  # trial ID N USERS REPEAT
    local id="$1" n="$2" users="$3" rep="$4"
    local d="$CAMPAIGN/trials/$id" units=() p ports=() junit="tpscale-jmeter-$id"
    mkdir -p "$d"
    log "=== Essai $id : N=$n, users=$users, répétition $rep"
    local power
    power="$(power_state)"
    grep -q '"battery": "Discharging"' <<<"$power" && log "ATTENTION : machine sur batterie, CPU possiblement bridé ($power)"
    products_up "$n" "$d"
    wait_discovery "$n"
    for p in "${PRODUCT_PORTS[@]:0:$n}"; do units+=("tpscale-prod-$p.service"); ports+=("$p"); done

    warmup "$junit" "$users" "$d"
    sleep 2

    local dur=$((RAMP + SETTLE + MEASURE + TAIL)) t_start t_end
    log "Mesure : ${dur}s (montée $RAMP + stabilisation $SETTLE + fenêtre $MEASURE + fin $TAIL)"
    "${PY[@]}" sample --out "$d/cpu.csv" --interval 1 \
        --units tpscale-eureka.service tpscale-lb.service "${units[@]}" "$junit.scope" &
    local spid=$!
    t_start=$(now_ms)
    run_jmeter "$junit" "$users" "$RAMP" "$dur" "$d/measured" || log "JMeter a renvoyé une erreur (voir $d/measured.out)"
    t_end=$(now_ms)
    kill "$spid" 2>/dev/null || true
    wait "$spid" 2>/dev/null || true

    cat >"$d/meta.json" <<EOF
{"id": "$id", "n": $n, "users": $users, "repeat": $rep,
 "ports": [$(IFS=,; echo "${ports[*]}")], "jmeter_unit": "$junit.scope",
 "ramp": $RAMP, "settle": $SETTLE, "measure": $MEASURE, "tail": $TAIL, "warmup_rates": [$WARMUP_RATES],
 "start_ms": $t_start, "end_ms": $t_end, "power_before": $power, "power_after": $(power_state)}
EOF
    echo "$id,$n,$users,$rep,$t_start,$t_end" >>"$CAMPAIGN/manifest.csv"
    grep -h 'summary =' "$d/measured.out" | tail -n 1 | sed 's/^/    /' >&2 || true
    products_down
    sleep "$COOLDOWN"
}

describe_machine() {
    {
        echo "date: $(date -Is)"
        echo "nproc: $(nproc)"
        lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core|Socket' || true
        free -h
        grep PRETTY_NAME /etc/os-release || true
        "$JAVA" -version 2>&1 | head -n 1
        "$JMETER" --version 2>/dev/null | grep -Eo '5\.[0-9.]+' | head -n 1 || true
    } >"$CAMPAIGN/machine.txt" 2>&1
}

check() {
    local ok=1 f
    for f in "$JAVA" "$JMETER" "$PLAN" "$EUREKA_JAR" "$LB_JAR" "$PRODUCT_JAR"; do
        [ -e "$f" ] || { echo "MANQUANT : $f"; ok=0; }
    done
    command -v systemd-run >/dev/null || { echo "MANQUANT : systemd-run"; ok=0; }
    python3 -c 'import matplotlib' 2>/dev/null || echo "Info : matplotlib absent, pas de figures"
    local maxn=0 n
    for n in "${INSTANCES[@]}"; do ((n > maxn)) && maxn=$n; done
    ((maxn <= ${#PRODUCT_PORTS[@]})) || { echo "PRODUCT_PORTS trop court pour N=$maxn"; ok=0; }
    for p in 8761 "$LB_PORT" "${PRODUCT_PORTS[@]}"; do port_busy "$p" && echo "Occupé : port $p"; done
    # échauffement compté à ~4 tranches (adaptatif : réel entre MIN et MAX)
    local per=$((25 + 4 * (WARMUP_STEP + 4) + RAMP + SETTLE + MEASURE + TAIL + 15 + COOLDOWN))
    local nc=$((${#INSTANCES[@]} * REPEATS)) nk=${#CALIB_LOADS[@]}
    echo "campaign  : N=(${INSTANCES[*]}) × $REPEATS répétitions à $USERS users = $nc essais ≈ $((nc * per / 60)) min"
    echo "calibrate : N=$CALIB_N, users=(${CALIB_LOADS[*]}) = $nk essais ≈ $((nk * per / 60)) min"
    echo "Les JAR doivent être reconstruits (./mvnw package -DskipTests) après toute modification du code."
    local bat cap
    bat=$(cat /sys/class/power_supply/BAT*/status 2>/dev/null | head -n 1)
    cap=$(cat /sys/class/power_supply/BAT*/capacity 2>/dev/null | head -n 1)
    [ -n "$bat" ] && echo "Batterie : $bat, $cap %"
    if [ "$bat" = "Discharging" ] || { [ -n "$cap" ] && ((cap < 60)); }; then
        echo "ATTENTION : brancher un chargeur suffisant et attendre une batterie > 60 % :"
        echo "            sur batterie faible, le CPU est bridé et les mesures sont faussées."
    fi
    ((ok)) && echo "Prérequis OK" || exit 1
}

new_campaign() {  # new_campaign 
    CAMPAIGN="$OUT_ROOT/$(date +%Y%m%d-%H%M%S)-$1"
    mkdir -p "$CAMPAIGN/trials"
    cp "$CONFIG" "$CAMPAIGN/config-used.sh"
    cp "$PLAN" "$CAMPAIGN/plan-used.jmx"
    echo "id,n,users,repeat,start_ms,end_ms" >"$CAMPAIGN/manifest.csv"
    describe_machine
    log "Campagne : $CAMPAIGN"
}

run_order() {  # run_order "INSTANCES" "LOADS" REPEATS
    # shellcheck disable=SC2086
    "${PY[@]}" order --instances $1 --loads $2 --repeats "$3" --seed "$SEED" >"$CAMPAIGN/order.txt"
    run_list "$CAMPAIGN/order.txt" 0
}

run_list() {  # run_list FICHIER_ORDRE DECALAGE_NUMEROTATION
    local file="$1" off="$2" total i=0 n u r
    total=$(grep -c . "$file")
    trap cleanup EXIT
    trap 'log "Interrompu"; exit 130' INT TERM
    infra_up
    while read -r n u r; do
        i=$((i + 1))
        log "--- [$i/$total]"
        trial "$(printf '%02d-n%d-u%d-r%d' "$((i + off))" "$n" "$u" "$r")" "$n" "$u" "$r"
    done <"$file"
    log "Analyse"
    "${PY[@]}" analyse "$CAMPAIGN" || log "Analyse échouée : relancer 'bash run.sh analyse $CAMPAIGN'"
    log "Terminé : $CAMPAIGN"
}

add_trials() {  # add_trials DOSSIER N NB_ESSAIS : compléter une campagne existante
    CAMPAIGN="$(cd "$1" && pwd)"
    local n="$2" k="$3" off r0 j f
    [ -d "$CAMPAIGN/trials" ] || die "$CAMPAIGN n'est pas un dossier de campagne"
    grep -q "^USERS=$USERS\b" "$CAMPAIGN/config-used.sh" ||
        die "USERS=$USERS diffère de la campagne ($(grep '^USERS=' "$CAMPAIGN/config-used.sh"))"
    off=$(find "$CAMPAIGN/trials" -mindepth 1 -maxdepth 1 -type d | wc -l)
    r0=$(find "$CAMPAIGN/trials" -mindepth 1 -maxdepth 1 -type d -name "*-n$n-u$USERS-r*" | sed 's/.*-r//' | sort -n | tail -n 1)
    f="$CAMPAIGN/order-add-$(date +%H%M%S).txt"
    : >"$f"
    for ((j = 1; j <= k; j++)); do echo "$n $USERS $((${r0:-0} + j))" >>"$f"; done
    log "Ajout de $k essai(s) N=$n à $CAMPAIGN"
    run_list "$f" "$off"
}

power_state() {  # alimentation : secteur, état et niveau de batterie, fréquence moyenne
    local ac bat cap mhz
    ac=$(cat /sys/class/power_supply/AC*/online 2>/dev/null | head -n 1)
    bat=$(cat /sys/class/power_supply/BAT*/status 2>/dev/null | head -n 1)
    cap=$(cat /sys/class/power_supply/BAT*/capacity 2>/dev/null | head -n 1)
    mhz=$(awk '/MHz/{s+=$4;n++} END{if(n) printf "%.0f", s/n}' /proc/cpuinfo)
    echo "{\"ac\": \"${ac:-?}\", \"battery\": \"${bat:-?}\", \"capacity\": \"${cap:-?}\", \"mhz_idle\": \"${mhz:-?}\"}"
}

case "$MODE" in
    check) check ;;
    calibrate)
        check
        new_campaign calibration
        run_order "$CALIB_N" "${CALIB_LOADS[*]}" 1 ;;
    campaign)
        check
        new_campaign scaling
        run_order "${INSTANCES[*]}" "$USERS" "$REPEATS" ;;
    analyse)
        [ -n "${2:-}" ] || die "usage : bash run.sh analyse DOSSIER_CAMPAGNE"
        "${PY[@]}" analyse "$2" ;;
    add)
        [ $# -ge 3 ] || die "usage : bash run.sh add DOSSIER_CAMPAGNE N [NB_ESSAIS]"
        check
        add_trials "$2" "$3" "${4:-$REPEATS}" ;;
    stop) cleanup ;;
    *) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
