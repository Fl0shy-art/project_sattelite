# `main.py`

## Rôle

Point d'entrée en ligne de commande. Il construit la configuration, lance la
simulation et les études paramétriques/économiques, puis écrit les graphiques
et le classeur.

## Fonctions

- `parse_args()` déclare les options et leurs valeurs par défaut :
  - `--days` : durée en jours, défaut `28`.
  - `--step-seconds` : pas d'échantillonnage, défaut `300`.
  - `--satellites` : taille de la constellation détaillée, défaut `8`.
  - `--base-load-kw` : consommation constante de la base, défaut `200 kW`.
  - `--max-satellites` : borne de la recherche des minimums, défaut `128`.
  - `--output-dir` : dossier des fichiers créés, défaut `output`.
- `main()` instancie `SimulationConfig`, appelle `simulate`,
  `study_efficiency`, `study_satellite_counts` et
  `top_satellite_solutions`, puis transmet leurs résultats aux fonctions
  d'export.

Le programme affiche la puissance produite, les énergies produite et
consommée, leur bilan net, le taux de couverture de la demande et les minimums
de satellites à 1 %, 10 % et 100 %. Il crée cinq graphiques, dont les
trajectoires orbitales 3D et le classement des solutions, et le classeur de
résultats.

## Exemple

```bash
python main.py --satellites 8 --max-satellites 128
```
