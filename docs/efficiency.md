# `lunar_power/efficiency.py`

## Rôle

Calcule deux études sans modifier la géométrie de référence :

- `study_efficiency(result, config)` réutilise la puissance optique calculée du
  résultat fourni. Comme le rendement global agit linéairement, il évalue les
  rendements entiers de 1 à 100 % sans refaire la propagation orbitale. Il
  rapporte puissance minimale, moyenne et maximale, énergie totale, couverture
  de la consommation et continuité.
- `study_satellite_counts(config, maximum_satellites=128)` génère les
  constellations par taille croissante, calcule leur puissance optique et
  mémorise les puissances minimale, moyenne et maximale au rendement global de
  100 %.
  Elle mémorise le premier nombre couvrant la charge pour chaque rendement
  et s'arrête lorsque les 100 valeurs sont couvertes, ou à la limite fournie.

## Critères et résultats

La continuité signifie que la puissance produite est au moins égale à la
consommation de base à chaque instant échantillonné. L'optimum de rendement est
le plus petit rendement entier qui satisfait ce critère ; il ne signifie pas un
coût minimum.

`EfficiencyStudy` contient les séries de statistiques des 100 rendements.
`SatelliteCountStudy.minimum_satellite_count` donne le premier nombre requis
pour chaque rendement ; `0` signifie qu'aucune solution n'a été trouvée dans la
limite testée. Les tableaux de statistiques d'activité sont indexés par le
nombre testé moins un : l'index `0` correspond à un satellite.

Les statistiques de puissance à 100 % sont réutilisées par
`lunar_power.economics` pour établir le rendement minimal par taille de
constellation sans recalculer la simulation.
