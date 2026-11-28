# `lunar_power/simulation.py`

## Rôle

Calcule les orbites circulaires, la visibilité du pôle Sud, l'éclairage par le
Soleil, puis la puissance et l'énergie échantillonnées.

## Structures et fonctions

- `SimulationResult` regroupe les tableaux de sortie. Les positions ont la
  forme `(instants, satellites, 3)` ; les autres tableaux par satellite ont la
  forme `(instants, satellites)`.
- `simulate(config)` réalise le calcul complet. L'énergie de chaque intervalle
  est intégrée par trapèzes, puis cumulée.
- `active_satellite_counts(config)` ne calcule que la géométrie et renvoie le
  nombre de satellites éclairés et visibles à chaque instant. Cette voie évite
  de produire les tableaux de puissance et d'énergie dans la recherche de
  constellations.
- `_satellite_positions`, `_visibility`, `_illumination` et
  `_sun_directions` sont les étapes internes.

## Unités et interprétation

Les temps sont en secondes, positions en mètres, élévations en degrés,
puissances en kW et énergies en kWh. L'éclairage utilise une ombre lunaire
cylindrique ; la visibilité est évaluée depuis la normale locale au pôle Sud.
Le modèle suppose une orbite circulaire analytique et n'intègre pas les
perturbations orbitales.

La puissance par satellite actif est :

```text
irradiance solaire × surface du miroir × rendement global / 1 000
```

Elle ne représente pas les limites d'un faisceau réel : la propagation vers le
récepteur est supposée parfaite.
