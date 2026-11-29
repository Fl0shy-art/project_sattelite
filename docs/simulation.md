# `lunar_power/simulation.py`

## Rôle

Calcule les orbites circulaires, la visibilité du pôle Sud, l'éclairage par le
Soleil, puis la puissance produite et consommée à chaque instant.

## Structures et fonctions

- `SimulationResult` regroupe les tableaux de sortie. Les positions ont la
  forme `(instants, satellites, 3)` ; les tableaux par satellite ont la forme
  `(instants, satellites)`. Il stocke aussi l'élévation, l'azimut et la
  puissance PV avant/après rendement global, ainsi que la consommation et le
  bilan de puissance. `unit_price_satellite` conserve l'estimation de coût
  unitaire issue de la configuration. `net_power_kw` est la production moins la charge ;
  `unmet_power_kw` indique le déficit lorsqu'il est positif.
- `simulate(config)` réalise le calcul complet. L'énergie de chaque intervalle
  est intégrée par trapèzes, puis cumulée.
- `satellite_power_potential(config)` calcule l'activité et la puissance PV
  avant le rendement global, sans intégrer l'énergie.
- `active_satellite_counts(config)` renvoie le nombre de satellites éclairés et
  visibles à chaque instant.
- `_satellite_positions`, `_visibility`, `_illumination` et
  `_sun_directions` sont les étapes internes.

## Unités et interprétation

Les temps sont en secondes, positions en mètres, élévations en degrés,
puissances en kW et énergies en kWh. L'éclairage utilise une ombre lunaire
cylindrique ; la visibilité est évaluée depuis la normale locale au pôle Sud.
Le modèle suppose une orbite circulaire analytique et n'intègre pas les
perturbations orbitales.

La consommation par défaut est une charge constante de 200 kW. L'énergie
consommée est intégrée sur les intervalles simulés ; aucun stockage n'est
appliqué, donc un déficit instantané reste un déficit non couvert.

Le miroir est orienté selon la bissectrice qui réfléchit les rayons solaires
vers le site. Le panneau suit le satellite actif de plus forte élévation.
Avant le rendement global, la puissance par satellite est :

```text
irradiance × surface du miroir × réflectivité × cos(incidence miroir)
× cos(incidence panneau) × efficacité PV × rendement global / 1 000
```

L'efficacité PV vaut `332 / 1361`. La puissance nominale des 602 m² de panneaux
est fournie à titre informatif, sans plafond total (choix demandé). Le modèle
ignore la divergence et l'interception réelle du faisceau ; toute la puissance
calculée est supposée parvenir au récepteur.
