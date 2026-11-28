# `lunar_power/config.py`

## Rôle

Contient les constantes physiques partagées, le générateur des phases
orbitales et la configuration immuable `SimulationConfig`.

## Constantes

- `GRAVITATIONAL_CONSTANT`, `MOON_MASS_KG` : déterminent la vitesse angulaire
  circulaire.
- `MOON_RADIUS_M` : rayon sphérique utilisé pour l'orbite et le site du pôle
  Sud.
- `SUN_SYNODIC_PERIOD_DAYS` : période simplifiée de la direction solaire dans
  le repère lunaire.
- `SECONDS_PER_DAY` : conversion des jours en secondes.

## `satellite_orbits(satellite_count)`

Retourne une séquence de couples `(RAAN, anomalie initiale)`, exprimés en
radians. Le premier plan reçoit `ceil(X/2)` satellites, le second `floor(X/2)`.
Les phases sont régulièrement espacées ; le second plan est décalé d'une
demi-période de son espacement. Pour `X=8`, les phases d'origine sont
conservées : quatre satellites par plan, décalés de 45° entre les plans.

## `SimulationConfig`

Dataclass gelée contenant la durée, le pas de temps, le nombre de satellites,
l'altitude, le seuil d'élévation, l'irradiance, la surface du miroir, le
rendement global, la consommation constante de la base (`base_load_kw`, 200 kW
par défaut) et la déclinaison solaire. La charge doit être strictement positive.

`__post_init__` vérifie les valeurs positives, les rendements entre 0 et 1,
l'élévation entre 0° et 90°, et la divisibilité exacte de la durée par le pas.
