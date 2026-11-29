# Synthèse de la campagne

Machine : 6 processeurs logiques. Valeurs CPU en cœurs moyens sur la fenêtre de mesure.
Débit et temps : moyenne des essais ; P95/P99 : moyenne des percentiles par essai.

| N | Users | Essais | Débit moyen (req/s) | Écart-type | Accélération | Efficacité | Moyenne (ms) | P95 (ms) | P99 (ms) | Erreurs | CPU Produits | CPU max/instance | CPU LB | CPU JMeter | CPU machine |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 | 1 | 2406 | 0 | 1.00 | 100 % | 2.02 | 3.0 | 38.0 | 0/144389 | 0.99 | 0.99 | 1.35 | 0.38 | 2.87 |
| 1 | 10 | 1 | 2668 | 0 | 1.00 | 100 % | 3.69 | 4.0 | 55.0 | 0/160089 | 0.99 | 0.99 | 1.28 | 0.36 | 2.76 |
| 1 | 20 | 1 | 2552 | 0 | 1.00 | 100 % | 7.77 | 52.0 | 57.0 | 0/153121 | 0.99 | 0.99 | 1.37 | 0.38 | 2.90 |
| 1 | 40 | 1 | 2582 | 0 | 1.00 | 100 % | 15.40 | 57.0 | 61.0 | 0/154941 | 0.99 | 0.99 | 1.46 | 0.41 | 3.01 |
| 1 | 60 | 1 | 2517 | 0 | 1.00 | 100 % | 23.75 | 65.0 | 69.0 | 0/151046 | 0.99 | 0.99 | 1.20 | 0.40 | 2.74 |
| 1 | 100 | 1 | 2577 | 0 | 1.00 | 100 % | 38.70 | 73.0 | 76.0 | 0/154641 | 0.99 | 0.99 | 1.31 | 0.40 | 2.88 |

## Essais individuels

| Essai | N | Users | Débit (req/s) | Moyenne (ms) | P95 | P99 | Erreurs | CPU par instance | CPU LB | CPU LB/req (ms) | Little | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 04-n1-u5-r1 | 1 | 5 | 2406 | 2.02 | 3 | 38 | 0 | 0.99 | 1.35 | 0.56 | 0.97 |  |
| 01-n1-u10-r1 | 1 | 10 | 2668 | 3.69 | 4 | 55 | 0 | 0.99 | 1.28 | 0.48 | 0.99 |  |
| 03-n1-u20-r1 | 1 | 20 | 2552 | 7.77 | 52 | 57 | 0 | 0.99 | 1.37 | 0.54 | 0.99 |  |
| 06-n1-u40-r1 | 1 | 40 | 2582 | 15.40 | 57 | 61 | 0 | 0.99 | 1.46 | 0.56 | 0.99 |  |
| 02-n1-u60-r1 | 1 | 60 | 2517 | 23.75 | 65 | 69 | 0 | 0.99 | 1.20 | 0.48 | 1.00 |  |
| 05-n1-u100-r1 | 1 | 100 | 2577 | 38.70 | 73 | 76 | 0 | 0.99 | 1.31 | 0.51 | 1.00 |  |

Little ≈ 1 attendu (débit × temps moyen / utilisateurs, modèle fermé sans pause) : un écart signale un temps passé hors des requêtes mesurées (côté JMeter).
