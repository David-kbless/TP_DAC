#!/usr/bin/env python3
"""Outils de l'étude de passage à l'échelle du service Produit.

  order    : ordre pseudo-aléatoire (graine fixée) des essais
  sample   : relevé périodique du CPU consommé par les unités systemd
  analyse  : statistiques par essai, synthèse par configuration, figures

Bibliothèque standard uniquement, sauf matplotlib (optionnel) pour les figures.
"""
import argparse
import csv
import json
import math
import os
import random
import signal
import statistics
import subprocess
import sys
import time
from pathlib import Path


# --------------------------------------------------------------------------- order
def cmd_order(a):
    """Randomisation par blocs : chaque répétition contient chaque configuration
    une fois, dans un ordre tiré au hasard. Évite qu'un effet temporel (machine
    qui chauffe, autre activité) se confonde avec le nombre d'instances."""
    rng = random.Random(a.seed)
    configs = [(n, u) for n in a.instances for u in a.loads]
    for r in range(1, a.repeats + 1):
        block = configs[:]
        rng.shuffle(block)
        for n, u in block:
            print(n, u, r)


# --------------------------------------------------------------------------- sample
def cgroup_path(unit):
    try:
        out = subprocess.run(['systemctl', '--user', 'show', '-p', 'ControlGroup',
                              '--value', unit], capture_output=True, text=True,
                             timeout=5).stdout.strip()
    except Exception:
        return None
    return out or None


def read_usage_usec(path):
    try:
        with open(f'/sys/fs/cgroup{path}/cpu.stat') as f:
            for line in f:
                k, v = line.split()
                if k == 'usage_usec':
                    return int(v)
    except OSError:
        return None
    return None


def read_proc_stat():
    with open('/proc/stat') as f:
        vals = [int(x) for x in f.readline().split()[1:]]
    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)  # idle + iowait
    total = sum(vals[:8])                                # sans guest (déjà compté)
    return total - idle, total


def cmd_sample(a):
    stop = False

    def handler(*_):
        nonlocal stop
        stop = True
    signal.signal(signal.SIGTERM, handler)
    signal.signal(signal.SIGINT, handler)
    paths = {}
    with open(a.out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['ts_ms', 'source', 'value'])
        while not stop:
            ts = int(time.time() * 1000)
            busy, total = read_proc_stat()
            w.writerow([ts, 'machine_busy_jiffies', busy])
            w.writerow([ts, 'machine_total_jiffies', total])
            for u in a.units:
                if u not in paths:
                    p = cgroup_path(u)
                    if p:
                        paths[u] = p
                p = paths.get(u)
                v = read_usage_usec(p) if p else None
                if v is not None:
                    w.writerow([ts, u, v])
            f.flush()
            t_end = time.time() + a.interval
            while not stop and time.time() < t_end:
                time.sleep(0.05)


# --------------------------------------------------------------------------- rate
def cmd_rate(a):
    """Débit (req/s) d'un JTL, hors montée initiale et fin du run."""
    ts = []
    with open(a.jtl, newline='') as f:
        for r in csv.DictReader(f):
            try:
                ts.append((int(r['timeStamp']), int(r['elapsed'])))
            except (KeyError, ValueError):
                continue
    if not ts:
        print(0)
        return
    w0 = min(t for t, _ in ts) + a.skip * 1000
    w1 = max(t + e for t, e in ts) - a.tail * 1000
    n = sum(1 for t, e in ts if t >= w0 and t + e <= w1)
    print(f'{n / max(0.001, (w1 - w0) / 1000):.1f}')


# --------------------------------------------------------------------------- analyse
def percentile(sorted_vals, p):
    """Rang le plus proche : valeur sous laquelle se trouvent p % des requêtes."""
    if not sorted_vals:
        return float('nan')
    k = max(0, math.ceil(p / 100 * len(sorted_vals)) - 1)
    return sorted_vals[k]


def interp(series, t):
    """Valeur d'un compteur cumulatif à l'instant t (interpolation linéaire)."""
    if not series or t < series[0][0] or t > series[-1][0]:
        return None
    for (t0, v0), (t1, v1) in zip(series, series[1:]):
        if t0 <= t <= t1:
            return v0 if t1 == t0 else v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return series[-1][1]


def load_cpu(path):
    series = {}
    if not path.exists():
        return series
    with open(path) as f:
        for row in csv.DictReader(f):
            series.setdefault(row['source'], []).append((int(row['ts_ms']), float(row['value'])))
    for s in series.values():
        s.sort()
    return series


def delta(series, src, w0, w1):
    s = series.get(src)
    a, b = interp(s, w0), interp(s, w1)
    return None if a is None or b is None else b - a


def analyse_trial(d, ncpu):
    meta = json.loads((d / 'meta.json').read_text())
    jtl = d / 'measured.jtl'
    rows = []
    with open(jtl, newline='') as f:
        for r in csv.DictReader(f):
            try:
                rows.append((int(r['timeStamp']), int(r['elapsed']), r['success'] == 'true'))
            except (KeyError, ValueError):
                continue
    if not rows:
        raise ValueError('aucun échantillon')
    first = min(r[0] for r in rows)
    last_end = max(r[0] + r[1] for r in rows)
    w0 = first + (meta['ramp'] + meta['settle']) * 1000
    w1 = w0 + meta['measure'] * 1000
    note = ''
    if w1 > last_end:
        note = f'fenêtre réduite de {(w1 - last_end) / 1000:.1f} s (run trop court)'
        w1 = last_end
    win_s = (w1 - w0) / 1000
    # Requêtes commencées ET terminées dans la fenêtre
    kept = [r for r in rows if r[0] >= w0 and r[0] + r[1] <= w1]
    lat = sorted(r[1] for r in kept)
    errors = sum(1 for r in kept if not r[2])
    res = {
        'trial': d.name, 'n': meta['n'], 'users': meta['users'], 'repeat': meta['repeat'],
        'window_s': round(win_s, 2), 'requests': len(kept),
        'throughput_rps': len(kept) / win_s,
        'mean_ms': statistics.fmean(lat) if lat else float('nan'),
        'p50_ms': percentile(lat, 50), 'p90_ms': percentile(lat, 90),
        'p95_ms': percentile(lat, 95), 'p99_ms': percentile(lat, 99),
        'max_ms': lat[-1] if lat else float('nan'),
        'errors': errors, 'error_pct': 100 * errors / len(kept) if kept else float('nan'),
    }
    # Stabilité : débit de la 1re moitié de la fenêtre vs 2e moitié
    mid = (w0 + w1) / 2
    h1 = sum(1 for r in kept if r[0] < mid)
    h2 = len(kept) - h1
    res['drift_pct'] = 100 * (h2 - h1) / h1 if h1 else float('nan')
    if abs(res['drift_pct']) > 10:
        note = (note + ' ; ' if note else '') + f"INSTABLE ({res['drift_pct']:+.0f} % entre les deux moitiés)"
    # Loi de Little (modèle fermé, sans pause) : users ≈ débit × temps moyen.
    res['little_ratio'] = res['throughput_rps'] * res['mean_ms'] / 1000 / meta['users']

    cpu = load_cpu(d / 'cpu.csv')

    def cores(unit):
        v = delta(cpu, unit, w0, w1)
        return None if v is None else v / 1e6 / win_s   # usage_usec -> cœurs moyens

    prod = [cores(f'tpscale-prod-{p}.service') for p in meta['ports']]
    res['cpu_products_each'] = ' '.join('NA' if c is None else f'{c:.2f}' for c in prod)
    known = [c for c in prod if c is not None]
    res['cpu_products_total'] = sum(known) if known else None
    res['cpu_products_max'] = max(known) if known else None
    res['cpu_lb'] = cores('tpscale-lb.service')
    res['cpu_eureka'] = cores('tpscale-eureka.service')
    res['cpu_jmeter'] = cores(meta['jmeter_unit'])
    db = delta(cpu, 'machine_busy_jiffies', w0, w1)
    dt = delta(cpu, 'machine_total_jiffies', w0, w1)
    res['cpu_machine'] = db / dt * ncpu if db is not None and dt else None
    if res['cpu_machine'] is not None:
        parts = [res[k] or 0 for k in ('cpu_products_total', 'cpu_lb', 'cpu_eureka', 'cpu_jmeter')]
        res['cpu_other'] = max(0.0, res['cpu_machine'] - sum(parts))
    else:
        res['cpu_other'] = None
    res['note'] = note
    return res


def mean_of(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None and not
            (isinstance(r[key], float) and math.isnan(r[key]))]
    return statistics.fmean(vals) if vals else None


def fmt(v, nd=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return 'NA'
    return f'{v:.{nd}f}' if isinstance(v, float) else str(v)


def cmd_analyse(a):
    camp = Path(a.campaign)
    ncpu = os.cpu_count()
    trials = []
    for d in sorted((camp / 'trials').iterdir()):
        if not (d / 'meta.json').exists() or not (d / 'measured.jtl').exists():
            continue
        try:
            trials.append(analyse_trial(d, ncpu))
        except Exception as e:
            print(f'[analyse] {d.name} ignoré : {e}', file=sys.stderr)
    if not trials:
        sys.exit('Aucun essai analysable.')

    # Témoin de vitesse de la machine : CPU du LB par requête (ms). Il ne dépend
    # presque pas de N ; s'il s'écarte de la médiane, la machine a ralenti
    # (fréquence réduite : batterie, température...) pendant cet essai.
    for t in trials:
        t['lb_ms_per_req'] = (t['cpu_lb'] * 1000 / t['throughput_rps']
                              if t['cpu_lb'] and t['throughput_rps'] else None)
    costs = sorted(t['lb_ms_per_req'] for t in trials if t['lb_ms_per_req'])
    if costs:
        med = costs[len(costs) // 2]
        for t in trials:
            c = t['lb_ms_per_req']
            if c and abs(c / med - 1) > 0.25:
                t['note'] = (t['note'] + ' ; ' if t['note'] else '') + \
                    f'MACHINE RALENTIE ? (CPU LB/req {c:.2f} ms vs médiane {med:.2f})'

    # Exclusions décidées par l'expérimentateur : "nom_essai  raison" par ligne
    excluded = {}
    ex = camp / 'exclude.txt'
    if ex.exists():
        for line in ex.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#'):
                name, _, why = line.partition(' ')
                excluded[name] = why.strip() or 'non précisée'
    for t in trials:
        t['excluded'] = excluded.get(t['trial'], '')
    all_trials = trials
    trials = [t for t in trials if not t['excluded']]
    if not trials:
        sys.exit('Tous les essais sont exclus.')

    keys = list(all_trials[0].keys())
    with open(camp / 'trials.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for t in sorted(all_trials, key=lambda t: (t['n'], t['users'], t['repeat'])):
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in t.items()})

    groups = {}
    for t in trials:
        groups.setdefault((t['n'], t['users']), []).append(t)
    summary = []
    for (n, u), rows in sorted(groups.items()):
        thr = [r['throughput_rps'] for r in rows]
        s = {
            'n': n, 'users': u, 'trials': len(rows),
            'thr_mean': statistics.fmean(thr),
            'thr_std': statistics.stdev(thr) if len(thr) > 1 else 0.0,
            'thr_min': min(thr), 'thr_max': max(thr),
            'mean_ms': mean_of(rows, 'mean_ms'), 'p50_ms': mean_of(rows, 'p50_ms'),
            'p95_ms': mean_of(rows, 'p95_ms'), 'p99_ms': mean_of(rows, 'p99_ms'),
            'p95_min': min(r['p95_ms'] for r in rows), 'p95_max': max(r['p95_ms'] for r in rows),
            'errors': sum(r['errors'] for r in rows),
            'requests': sum(r['requests'] for r in rows),
            'cpu_products_total': mean_of(rows, 'cpu_products_total'),
            'cpu_products_max': mean_of(rows, 'cpu_products_max'),
            'cpu_lb': mean_of(rows, 'cpu_lb'), 'cpu_jmeter': mean_of(rows, 'cpu_jmeter'),
            'cpu_eureka': mean_of(rows, 'cpu_eureka'),
            'cpu_machine': mean_of(rows, 'cpu_machine'), 'cpu_other': mean_of(rows, 'cpu_other'),
        }
        summary.append(s)
    # Accélération / efficacité par rapport à N = plus petit N, à charge égale
    for s in summary:
        base = min((b for b in summary if b['users'] == s['users']), key=lambda b: b['n'])
        s['speedup'] = s['thr_mean'] / base['thr_mean']
        s['efficiency'] = s['speedup'] / (s['n'] / base['n'])
    with open(camp / 'summary.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        for s in summary:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()})

    write_markdown(camp, summary, all_trials, ncpu)
    try:
        make_figures(camp, summary, trials, ncpu)
    except ImportError:
        print('[analyse] matplotlib absent : pas de figures', file=sys.stderr)
    print((camp / 'summary.md').read_text())


def write_markdown(camp, summary, trials, ncpu):
    L = ['# Synthèse de la campagne', '',
         f'Machine : {ncpu} processeurs logiques. Valeurs CPU en cœurs moyens sur la fenêtre de mesure.',
         'Débit et temps : moyenne des essais ; P95/P99 : moyenne des percentiles par essai.', '',
         '| N | Users | Essais | Débit moyen (req/s) | Écart-type | Accélération | Efficacité '
         '| Moyenne (ms) | P95 (ms) | P99 (ms) | Erreurs | CPU Produits | CPU max/instance '
         '| CPU LB | CPU JMeter | CPU machine |',
         '|' + '---:|' * 16]
    for s in summary:
        L.append('| ' + ' | '.join([
            str(s['n']), str(s['users']), str(s['trials']), fmt(s['thr_mean'], 0),
            fmt(s['thr_std'], 0), fmt(s['speedup'], 2), f"{s['efficiency'] * 100:.0f} %",
            fmt(s['mean_ms'], 2), fmt(s['p95_ms'], 1), fmt(s['p99_ms'], 1),
            f"{s['errors']}/{s['requests']}", fmt(s['cpu_products_total'], 2),
            fmt(s['cpu_products_max'], 2), fmt(s['cpu_lb'], 2), fmt(s['cpu_jmeter'], 2),
            fmt(s['cpu_machine'], 2)]) + ' |')
    L += ['', '## Essais individuels', '',
          '| Essai | N | Users | Débit (req/s) | Moyenne (ms) | P95 | P99 | Erreurs '
          '| CPU par instance | CPU LB | CPU LB/req (ms) | Little | Note |', '|' + '---|' * 13]
    for t in sorted(trials, key=lambda t: (t['n'], t['users'], t['repeat'])):
        L.append('| ' + ' | '.join([
            t['trial'], str(t['n']), str(t['users']), fmt(t['throughput_rps'], 0),
            fmt(t['mean_ms'], 2), str(t['p95_ms']), str(t['p99_ms']), str(t['errors']),
            t['cpu_products_each'], fmt(t['cpu_lb'], 2), fmt(t['lb_ms_per_req'], 2),
            fmt(t['little_ratio'], 2),
            (f"**EXCLU : {t['excluded']}** " if t['excluded'] else '') + t['note']]) + ' |')
    n_ex = sum(1 for t in trials if t['excluded'])
    if n_ex:
        L += ['', f'{n_ex} essai(s) exclu(s) de la synthèse (voir exclude.txt), conservés ci-dessus.']
    L += ['', 'Little ≈ 1 attendu (débit × temps moyen / utilisateurs, modèle fermé sans pause) : '
          'un écart signale un temps passé hors des requêtes mesurées (côté JMeter).', '']
    (camp / 'summary.md').write_text('\n'.join(L))


# --------------------------------------------------------------------------- figures
# Palette catégorielle de référence (ordre fixe), encres de texte neutres.
C1, C2, C3, C4 = '#257de0', '#f47230', '#00b894', '#f2a600'
INK, INK2, GRID, NEUTRAL = '#191919', '#666666', '#e6e6e6', '#9a9a9a'


def setup_axes(ax, title, xlabel, ylabel):
    ax.set_title(title, loc='left', fontsize=12, color=INK, pad=12)
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_ylabel(ylabel, color=INK2)
    ax.grid(axis='y', color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color('#bdbdbd')
    ax.tick_params(colors=INK2)


def make_figures(camp, summary, trials, ncpu):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'figure.dpi': 150, 'savefig.bbox': 'tight'})
    figdir = camp / 'figures'
    figdir.mkdir(exist_ok=True)

    ns = sorted({s['n'] for s in summary})
    us = sorted({s['users'] for s in summary})
    if len(ns) > 1:                  # campagne : x = nombre d'instances
        xkey, xlabel, fixed = 'n', "Nombre d'instances Produit", f'{us[0]} utilisateurs' if len(us) == 1 else ''
    else:                            # calibration : x = nombre d'utilisateurs
        xkey, xlabel, fixed = 'users', 'Utilisateurs simultanés', f"{ns[0]} instance{'s' if ns[0] > 1 else ''}"
    S = sorted(summary, key=lambda s: s[xkey])
    xs = [s[xkey] for s in S]

    # 1. Débit
    fig, ax = plt.subplots(figsize=(7, 4.2))
    setup_axes(ax, f'Débit selon {xlabel.lower()} ({fixed})', xlabel, 'Débit (requêtes/s)')
    ax.scatter([t[xkey] for t in trials], [t['throughput_rps'] for t in trials],
               s=22, color=C1, alpha=0.35, linewidths=0, label='Essai')
    ax.plot(xs, [s['thr_mean'] for s in S], color=C1, linewidth=2, marker='o',
            markersize=7, markeredgecolor='white', markeredgewidth=1.5, label='Moyenne des essais')
    if xkey == 'n':
        b = S[0]
        ideal = [b['thr_mean'] * x / b['n'] for x in xs]
        ax.plot(xs, ideal, color=NEUTRAL, linewidth=1.5, linestyle='--',
                label='Idéal linéaire (N × débit à 1 instance)')
        ax.set_xticks(xs)
    for x, s in zip(xs, S):
        ax.annotate(f"{s['thr_mean']:.0f}", (x, s['thr_mean']), textcoords='offset points',
                    xytext=(0, 9), ha='center', fontsize=9, color=INK)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, loc='upper left', fontsize=9)
    fig.savefig(figdir / 'debit.png')
    plt.close(fig)

    # 2. Temps de réponse
    fig, ax = plt.subplots(figsize=(7, 4.2))
    setup_axes(ax, f'Temps de réponse selon {xlabel.lower()} ({fixed})', xlabel, 'Temps de réponse (ms)')
    for key, col, name in (('mean_ms', C1, 'Moyenne'), ('p95_ms', C2, 'P95'), ('p99_ms', C3, 'P99')):
        ys = [s[key] for s in S]
        ax.plot(xs, ys, color=col, linewidth=2, marker='o', markersize=7,
                markeredgecolor='white', markeredgewidth=1.5, label=name)
        ax.annotate(name, (xs[-1], ys[-1]), textcoords='offset points', xytext=(8, 0),
                    va='center', fontsize=9, color=INK)
    if xkey == 'n':
        ax.set_xticks(xs)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, loc='upper left', fontsize=9, bbox_to_anchor=(0, -0.15), ncol=3)
    fig.savefig(figdir / 'temps-reponse.png')
    plt.close(fig)

    # 3. Répartition du CPU de la machine
    fig, ax = plt.subplots(figsize=(7, 4.2))
    setup_axes(ax, f'CPU consommé pendant la mesure ({fixed})', xlabel, 'Cœurs utilisés (moyenne)')
    bottom = [0.0] * len(S)
    width = 0.6 if xkey == 'n' else max(1.0, min(b - a for a, b in zip(xs, xs[1:])) * 0.6) if len(xs) > 1 else 0.6
    for key, col, name in (('cpu_products_total', C1, 'Instances Produit'), ('cpu_lb', C2, 'Load balancer'),
                           ('cpu_jmeter', C3, 'JMeter'), ('cpu_other', C4, 'Reste (Eureka, système…)')):
        vals = [s[key] or 0 for s in S]
        ax.bar(xs, vals, width=width, bottom=bottom, color=col, edgecolor='white',
               linewidth=2, label=name)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.axhline(ncpu, color=INK2, linewidth=1, linestyle=':')
    ax.annotate(f'Capacité machine : {ncpu} cœurs', (xs[0], ncpu), textcoords='offset points',
                xytext=(-10, 5), fontsize=9, color=INK2)
    if xkey == 'n':
        ax.set_xticks(xs)
    ax.set_ylim(0, ncpu * 1.12)
    ax.legend(frameon=False, loc='upper left', fontsize=8, ncol=2, bbox_to_anchor=(0, -0.15))
    fig.savefig(figdir / 'cpu.png')
    plt.close(fig)

    # 4. Efficacité (campagne seulement)
    if xkey == 'n':
        fig, ax = plt.subplots(figsize=(7, 4.2))
        setup_axes(ax, "Efficacité du passage à l'échelle", xlabel, 'Efficacité (%)')
        eff = [s['efficiency'] * 100 for s in S]
        ax.bar(xs, eff, width=0.5, color=C1, edgecolor='white', linewidth=2)
        ax.axhline(100, color=NEUTRAL, linewidth=1.5, linestyle='--')
        for x, e in zip(xs, eff):
            ax.annotate(f'{e:.0f} %', (x, e), textcoords='offset points', xytext=(0, 5),
                        ha='center', fontsize=9, color=INK)
        ax.set_xticks(xs)
        ax.set_ylim(0, 115)
        fig.savefig(figdir / 'efficacite.png')
        plt.close(fig)
    print(f'[analyse] figures dans {figdir}', file=sys.stderr)


# --------------------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    o = sub.add_parser('order')
    o.add_argument('--instances', type=int, nargs='+', required=True)
    o.add_argument('--loads', type=int, nargs='+', required=True)
    o.add_argument('--repeats', type=int, required=True)
    o.add_argument('--seed', type=int, required=True)
    s = sub.add_parser('sample')
    s.add_argument('--out', required=True)
    s.add_argument('--interval', type=float, default=1.0)
    s.add_argument('--units', nargs='+', required=True)
    an = sub.add_parser('analyse')
    an.add_argument('campaign')
    ra = sub.add_parser('rate')
    ra.add_argument('jtl')
    ra.add_argument('--skip', type=float, default=5)
    ra.add_argument('--tail', type=float, default=2)
    a = p.parse_args()
    {'order': cmd_order, 'sample': cmd_sample, 'analyse': cmd_analyse, 'rate': cmd_rate}[a.cmd](a)


if __name__ == '__main__':
    main()
