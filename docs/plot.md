# `lunar_power/plot.py`

## Rôle

Produit les quatre figures PNG de l'application. Le backend non interactif
`Agg` permet de générer les images en ligne de commande sans écran.

- `write_plot` : plage quotidienne min.–max., moyenne quotidienne,
  consommation de base, couverture de la demande et courbes d'énergies
  produite/consommée. Le regroupement quotidien rend le PNG lisible ; le
  classeur conserve tous les échantillons d'origine.
- `write_efficiency_plot` : puissances minimale, moyenne et maximale en
  fonction du rendement, consommation, seuil calculé et rendement entier conseillé.
- `write_satellite_count_plot` : nombre minimal de satellites requis pour
  couvrir la consommation en fonction du rendement, avec repères à 1 %, 10 % et 100 %.
- `write_orbit_plot` : surface lunaire, trajectoires 3D et liens des satellites
  actifs vers le pôle Sud au dernier instant.

Les valeurs calculées et celles du classeur conservent leur précision complète.
Le formatage des axes est uniquement visuel : séparateurs de milliers et
décimale française. `_format_number` centralise cette présentation et
`_style_axis` applique la grille et les fonds communs.
