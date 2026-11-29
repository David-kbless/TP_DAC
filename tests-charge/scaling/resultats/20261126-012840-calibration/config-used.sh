# Paramètres de l'étude de passage à l'échelle (lu par run.sh).
# Modifier ici, jamais dans run.sh. Une copie est archivée avec chaque campagne.

ROOT='/home/kossiy/3A/TP_DAC'
JAVA='/usr/lib/jvm/java-25-openjdk-amd64/bin/java'
JMETER="$HOME/outils/apache-jmeter-5.6.3/bin/jmeter"
PLAN="$ROOT/tests-charge/produits.jmx"
OUT_ROOT="$ROOT/tests-charge/scaling/resultats"

EUREKA_JAR="$ROOT/eureka-server/target/eureka-server-0.0.1-SNAPSHOT.jar"
LB_JAR="$ROOT/produit-lb/target/produit-lb-0.0.1-SNAPSHOT.jar"
PRODUCT_JAR="$ROOT/produit-service/target/produit-service-0.0.1-SNAPSHOT.jar"

LB_PORT=8086
# Ports des instances Produit, dans l'ordre d'utilisation (8086 = LB, éviter).
PRODUCT_PORTS=(8084 8085 8087 8088 8089)

# --- Variable étudiée : nombre d'instances Produit ---------------------------
INSTANCES=(1 2 3 4)
REPEATS=3              # essais par valeur de N (5 si le temps le permet)
SEED=20261126          # graine de l'ordre aléatoire des essais

# --- Charge FIXE pour toute la campagne --------------------------------------
# À choisir avec "run.sh calibrate" : une charge qui sature 1 instance.
USERS=60

# --- Calibration (N fixe, charge variable) : sert UNIQUEMENT à choisir USERS --
CALIB_N=1
CALIB_LOADS=(5 10 20 40 60 100)

# --- Déroulement d'un essai (secondes) ---------------------------------------
# Échauffement adaptatif (jeté) : tranches de WARMUP_STEP s répétées jusqu'à ce que
# le débit varie de moins de WARMUP_TOL % entre deux tranches. Une instance neuve
# limitée à 1 CPU met 1 à 2 min à finir sa compilation JIT : ne pas raccourcir.
WARMUP_STEP=30
WARMUP_MIN_STEPS=3
WARMUP_MAX_STEPS=12
WARMUP_TOL=5
RAMP=5         # montée des utilisateurs dans le run mesuré
SETTLE=10      # stabilisation après la montée, exclue des mesures
MEASURE=60     # fenêtre de mesure retenue
TAIL=3         # fin du run exclue (arrêt des threads)
COOLDOWN=5     # pause entre deux essais
DISCOVERY_TIMEOUT=120

# --- Ressources -----------------------------------------------------------
# Chaque instance Produit : budget identique (passage à l'échelle horizontal).
PRODUCT_CPU_QUOTA='100%'
PRODUCT_MEM_MAX='512M'
PRODUCT_JVM_OPTS='-Xms128m -Xmx256m -XX:ActiveProcessorCount=1'

# LB, Eureka et JMeter : vide = pas de limite. Leur CPU est mesuré dans tous les cas.
LB_CPU_QUOTA=''
JMETER_JVM_ARGS='-Xms256m -Xmx1g'

# Optionnel : réserver des cœurs (ex. '5') pour isoler JMeter des services.
# Vide = l'ordonnanceur répartit librement sur toute la machine.
JMETER_CPUS=''
SERVICES_CPUS=''
