# Synthèse de la campagne

Machine : 6 processeurs logiques. Valeurs CPU en cœurs moyens sur la fenêtre de mesure.
Débit et temps : moyenne des essais ; P95/P99 : moyenne des percentiles par essai.

| N | Users | Essais | Débit moyen (req/s) | Écart-type | Accélération | Efficacité | Moyenne (ms) | P95 (ms) | P99 (ms) | Erreurs | CPU Produits | CPU max/instance | CPU LB | CPU JMeter | CPU machine |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 | 1 | 1065 | 0 | 1.00 | 100 % | 4.61 | 9.0 | 74.0 | 0/63910 | 1.00 | 1.00 | 0.69 | 0.30 | 2.15 |
| 1 | 10 | 1 | 431 | 0 | 1.00 | 100 % | 23.07 | 81.0 | 84.0 | 0/25836 | 1.00 | 1.00 | 0.48 | 0.23 | 1.87 |
| 1 | 20 | 1 | 420 | 0 | 1.00 | 100 % | 47.41 | 91.0 | 95.0 | 0/25199 | 1.00 | 1.00 | 0.46 | 0.24 | 1.87 |
| 1 | 40 | 1 | 2035 | 0 | 1.00 | 100 % | 19.59 | 80.0 | 89.0 | 0/122079 | 0.99 | 0.99 | 1.01 | 0.33 | 2.49 |
| 1 | 60 | 1 | 405 | 0 | 1.00 | 100 % | 147.64 | 199.0 | 206.0 | 0/24300 | 1.00 | 1.00 | 0.47 | 0.23 | 1.89 |
| 1 | 100 | 1 | 2077 | 0 | 1.00 | 100 % | 48.00 | 110.0 | 187.0 | 0/124634 | 0.99 | 0.99 | 1.05 | 0.34 | 2.50 |

## Essais individuels

| Essai | N | Users | Débit (req/s) | Moyenne (ms) | P95 | P99 | Erreurs | CPU par instance | CPU LB | Little | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 04-n1-u5-r1 | 1 | 5 | 1065 | 4.61 | 9 | 74 | 0 | 1.00 | 0.69 | 0.98 | INSTABLE (+416 % entre les deux moitiés) |
| 01-n1-u10-r1 | 1 | 10 | 431 | 23.07 | 81 | 84 | 0 | 1.00 | 0.48 | 0.99 | INSTABLE (+47 % entre les deux moitiés) |
| 03-n1-u20-r1 | 1 | 20 | 420 | 47.41 | 91 | 95 | 0 | 1.00 | 0.46 | 1.00 | INSTABLE (+49 % entre les deux moitiés) |
| 06-n1-u40-r1 | 1 | 40 | 2035 | 19.59 | 80 | 89 | 0 | 0.99 | 1.01 | 1.00 | INSTABLE (+81 % entre les deux moitiés) |
| 02-n1-u60-r1 | 1 | 60 | 405 | 147.64 | 199 | 206 | 0 | 1.00 | 0.47 | 1.00 | INSTABLE (+41 % entre les deux moitiés) |
| 05-n1-u100-r1 | 1 | 100 | 2077 | 48.00 | 110 | 187 | 0 | 0.99 | 1.05 | 1.00 | INSTABLE (+88 % entre les deux moitiés) |

Little ≈ 1 attendu (débit × temps moyen / utilisateurs, modèle fermé sans pause) : un écart signale un temps passé hors des requêtes mesurées (côté JMeter).
