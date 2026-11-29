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
- `SATELLITE_MASS_TONNES` et `LAUNCH_PRICE_PER_TONNE` : hypothèses utilisées
  pour estimer le coût de lancement d'un satellite.

## `satellite_orbits(satellite_count)`

Retourne une séquence de couples `(RAAN, anomalie initiale)`, exprimés en
radians. Le premier plan reçoit `ceil(X/2)` satellites, le second `floor(X/2)`.
Les phases sont régulièrement espacées ; le second plan est décalé d'une
demi-période de son espacement. Pour `X=8`, les phases d'origine sont
conservées : quatre satellites par plan, décalés de 45° entre les plans.

## `SimulationConfig`

Dataclass gelée contenant la durée, le pas de temps, le nombre de satellites,
l'altitude, le seuil d'élévation, l'irradiance, la surface et la réflectivité du
miroir, l'aire et la puissance surfacique nominale des panneaux, le rendement
global, la consommation constante de la base (`base_load_kw`, 200 kW par
défaut) et la déclinaison solaire. `panel_conversion_efficiency` dérive
l'efficacité PV du rapport puissance surfacique/irradiance ;
`panel_rated_power_kw` rapporte la puissance nominale sans imposer de plafond ;
`satellite_unit_price` estime le prix du lancement d'un satellite à partir des
constantes de masse et de tarif. Avec les valeurs actuelles, ce prix est de
3 000 000 000 unités monétaires par satellite (la devise n'est pas spécifiée).

`__post_init__` rejette également les paramètres flottants non finis, vérifie
les valeurs positives, les rendements/réflectivité entre 0 et 1, l'élévation
entre 0° et 90°, et la divisibilité exacte de la durée par le pas. La charge
doit être strictement positive.
