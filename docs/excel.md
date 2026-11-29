# `lunar_power/excel.py`

## Rôle

`write_workbook(result, config, efficiency_study, satellite_count_study, path)`
écrit les résultats détaillés dans un classeur `.xlsx`.

## Feuilles produites

- **Résumé** : paramètres de mission, puissance produite, consommation
  demandée, énergie consommée, bilan net, continuité et rendement minimal.
- **Temps** : une ligne par instant, avec nombre de satellites actifs,
  puissance totale, charge, bilan de puissance, énergie produite/consommée
  d'intervalle et cumulée, et indicateur de demande satisfaite.
- **Détail 20 min** : une ligne par intervalle de 20 minutes, avec le jour et
  l'heure de fin, le nombre de satellites actifs à cet instant, puis pour
  chaque satellite son état actif, son élévation/azimut, sa position et
  l'énergie envoyée pendant les 20 minutes précédentes. La feuille identifie
  aussi le satellite principal (élévation maximale) et les angles conseillés
  du panneau PV.
  Lorsque les instants de 20 minutes ne coïncident pas avec le pas de
  simulation, positions et énergie cumulée sont interpolées, et l'état actif
  provient de l'échantillon de simulation le plus proche.
- **Satellites** : positions X/Y/Z, élévation, éclairage, visibilité, puissance
  et énergie de chaque satellite à chaque instant du pas de simulation.
- **Rendement** : statistiques séparées pour chaque valeur de 1 à 100 %.
- **Satellites requis** : plus petite constellation couvrant la consommation pour
  chaque rendement. Une valeur `>N` indique que la recherche jusqu'à N n'a pas
  trouvé de solution.
- **Constellations** : nombre testé, activité min./moy./max. et couverture au
  rendement configuré.
- **Top 5 solutions** : jusqu'à cinq constellations qui couvrent la demande en
  continu, avec prix unitaire/total, rendement minimal requis et puissances
  minimale, moyenne et maximale.

Les feuilles ont des en-têtes en gras, un filtre et des colonnes ajustées. Les
fonctions `_style_header` et `_fit_columns` partagent ces règles de présentation.
