# `main.py`

## Rôle

Point d'entrée en ligne de commande. Il construit la configuration, lance la
simulation et les deux études paramétriques, puis écrit les graphiques et le
classeur.

## Fonctions

- `parse_args()` déclare les options et leurs valeurs par défaut :
  - `--days` : durée en jours, défaut `28`.
  - `--step-seconds` : pas d'échantillonnage, défaut `300`.
  - `--satellites` : taille de la constellation détaillée, défaut `8`.
  - `--max-satellites` : borne de la recherche des minimums, défaut `128`.
  - `--output-dir` : dossier des fichiers créés, défaut `output`.
- `main()` instancie `SimulationConfig`, appelle `simulate`,
  `study_efficiency` et `study_satellite_counts`, puis transmet leurs résultats
  aux fonctions d'export.

Le programme affiche la puissance, l'énergie, le taux de couverture et les
minimums de satellites à 1 %, 10 % et 100 %. Les valeurs détaillées sont dans le
classeur.

## Exemple

```bash
python main.py --satellites 8 --max-satellites 128
```
