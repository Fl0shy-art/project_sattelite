# `lunar_power/excel.py`

## Rôle

`write_workbook(result, config, efficiency_study, satellite_count_study, path)`
écrit les résultats détaillés dans un classeur `.xlsx`.

## Feuilles produites

- **Résumé** : paramètres de mission, puissance, énergie, continuité et
  rendement minimal.
- **Temps** : une ligne par instant, avec nombre de satellites actifs,
  puissance totale, énergie d'intervalle et énergie cumulée.
- **Satellites** : positions X/Y/Z, élévation, éclairage, visibilité, puissance
  et énergie de chaque satellite à chaque instant.
- **Rendement** : statistiques séparées pour chaque valeur de 1 à 100 %.
- **Satellites requis** : plus petite constellation satisfaisant la cible pour
  chaque rendement. Une valeur `>N` indique que la recherche jusqu'à N n'a pas
  trouvé de solution.
- **Constellations** : nombre testé, activité min./moy./max. et couverture au
  rendement configuré.

Les feuilles ont des en-têtes en gras, un filtre et des colonnes ajustées. Les
fonctions `_style_header` et `_fit_columns` partagent ces règles de présentation.
