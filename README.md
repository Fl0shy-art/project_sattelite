# Étude d'une alimentation lunaire par satellites miroirs

La [documentation générale et les fiches par fichier](docs/README.md) décrivent
le modèle, ses limites, les options et l'architecture du projet.

Ce projet simule une constellation de huit satellites miroirs répartis sur deux
orbites polaires afin d'estimer la puissance solaire disponible pour une base au
pôle Sud lunaire.

## Hypothèses du modèle

- Orbites circulaires à 1 000 km d'altitude autour d'une Lune sphérique.
- Huit satellites répartis sur deux plans orbitaux polaires, avec un décalage
  de phase de 45° entre les plans.
- Simulation de 28 jours, échantillonnée toutes les 5 minutes.
- Irradiance solaire de 1 361 W/m² et miroir de 1 600 m² par satellite.
- Rendement global de 100 % dans la simulation par défaut. Ce rendement
  regroupe les pertes optiques, de transfert et de conversion.
- Un satellite contribue lorsqu'il est éclairé et visible depuis le site avec
  une élévation minimale de 15°.

Le calcul suppose que chaque miroir peut suivre le Soleil et diriger toute sa
puissance vers la base, sans pertes de faisceau ni contrainte de pointage. La
base est maintenant modélisée avec une consommation constante de 200 kW, valeur
de référence choisie pour l'étude et non une mesure réelle de ses besoins. Le
schéma fourni indique 602 m² de panneaux à 332 W/m², soit environ 199,9 kW de
production nominale ; cette donnée concerne la production, pas la consommation,
et la capacité des panneaux n'est pas encore modélisée séparément. La
simulation ne modélise pas le relief du cratère, les perturbations orbitales,
le stockage d'énergie, ni les limites thermiques ou mécaniques. Une puissance
produite inférieure à la charge est signalée comme un déficit, sans supposer de
batterie pour le compenser.

Une étude de sensibilité calcule également les résultats pour chaque rendement
entier de 1 à 100 %. Le rendement minimal requis est celui qui maintient la
puissance au-dessus de 200 kW pendant toute la simulation. L'optimum affiché
est le plus petit rendement entier satisfaisant ce critère ; il ne représente
pas une optimisation économique, faute de modèle de coûts.

La consommation peut être changée avec `--base-load-kw`. Le nombre de
satellites est configurable. La recherche teste les constellations de 1 jusqu'à
la limite donnée et cherche, pour chaque rendement de 1 à 100 %, le premier
nombre couvrant la consommation en continu. Les satellites sont répartis au
plus également entre les deux plans polaires.

## Installation et lancement

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Les fichiers sont créés dans `output/` :

- `production_lunaire.png` : puissance instantanée et énergie cumulée.
- `rendement_vs_puissance.png` : puissance minimale et moyenne selon le
  rendement global, avec le seuil requis.
- `nombre_satellites_vs_rendement.png` : minimum de satellites requis selon le
  rendement.
- `simulation_lunaire.xlsx` : résumé, données temporelles et détails par
  satellite (position, visibilité, puissance et énergie), plus une feuille
  comparant les rendements et deux feuilles sur les constellations testées et
  le nombre minimum requis.

La durée, le pas de temps et le dossier de sortie peuvent être modifiés :

```bash
python main.py --days 28 --step-seconds 300 --satellites 8 \
  --base-load-kw 200 \
  --max-satellites 128 --output-dir output
```

Pour lancer les tests :

```bash
python -m unittest discover -s tests
```

## Envoyer les modifications sur GitHub

Depuis un terminal ouvert dans le dépôt, lance :

```bash
./push.sh
```

Le script vérifie la branche distante, exécute les tests, affiche les fichiers
qui seront commités, puis demande confirmation avant le commit et le push.
Il utilise la destination configurée pour la branche courante. Les fichiers
ignorés par Git, comme `output/` et `.venv/`, ne sont pas envoyés.
