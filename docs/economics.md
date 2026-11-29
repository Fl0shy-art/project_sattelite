# `lunar_power/economics.py`

## Rôle

Classe les constellations selon le prix de lancement estimé, le nombre de
satellites, le rendement minimal nécessaire et la puissance obtenue.

## Structures et fonctions

- `SatelliteSolution` regroupe le nombre de satellites, le rendement minimal
  requis, le prix unitaire/total et les puissances minimale, moyenne et
  maximale.
- `top_satellite_solutions(study, config, limit=5)` réutilise les statistiques
  de `study_satellite_counts`. Pour chaque nombre de satellites testé, il
  retient le rendement entier le plus faible couvrant la charge à chaque
  instant échantillonné, puis trie les solutions selon le prix total, le nombre
  de satellites, le rendement et enfin la puissance maximale.

Le coût utilise les hypothèses du module `config` : masse de 2 000 tonnes par
satellite et tarif de lancement de 1 500 000 unités monétaires par tonne, soit
3 000 000 000 unités par satellite. Aucune devise n'est spécifiée. Si la limite
de recherche ne contient pas de solution réalisable, le résultat est un tuple
vide.
