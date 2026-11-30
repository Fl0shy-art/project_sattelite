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
- Réflectivité du miroir de 85 %. Le modèle oriente idéalement le miroir pour
  réfléchir la lumière vers le pôle Sud et tient compte de l'incidence sur le
  miroir et le panneau.
- Rendement PV estimé par `332 / 1 361`, à partir de la puissance surfacique
  du schéma. Le rendement global supplémentaire vaut 100 % par défaut.
- Champ PV de 602 m², soit 199,864 kW nominaux. Sur demande, cette puissance
  nominale est informative et n'est pas appliquée comme plafond total.
- Un satellite contribue lorsqu'il est éclairé et visible depuis le site avec
  une élévation minimale de 15°.

La base est modélisée avec une consommation constante de 200 kW, valeur de
référence et non mesure réelle de ses besoins. Le panneau est supposé pouvoir
s'orienter vers le satellite actif le plus haut ; le modèle ne représente ni la
dispersion du faisceau, ni les contraintes mécaniques/thermiques, ni le relief,
les perturbations orbitales ou le stockage. La puissance calculée peut dépasser
la puissance nominale PV de 199,864 kW, car aucun plafond total n'est appliqué.
Une production inférieure à la charge est signalée comme un déficit.

Une étude de sensibilité calcule également les résultats pour chaque rendement
entier de 1 à 100 %. Le rendement minimal requis est celui qui maintient la
puissance au-dessus de 200 kW pendant toute la simulation. L'optimum affiché
est le plus petit rendement entier satisfaisant ce critère. Le classement
économique séparé ne considère que le coût estimé de lancement ; il ne modélise
pas les coûts de fabrication, d'exploitation ni les autres dépenses de mission.

La consommation peut être changée avec `--base-load-kw`. Le nombre de
satellites est configurable. La recherche teste les constellations de 1 jusqu'à
la limite donnée et cherche, pour chaque rendement de 1 à 100 %, le premier
nombre couvrant la consommation en continu. Les satellites sont répartis au
plus également entre les deux plans polaires.

## Installation et lancement

Pour la liste des outils nécessaires et les étapes détaillées selon le système
d'exploitation, consulte le [guide d'installation](GUIDE_INSTALLATION.md).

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
- `top_5_solutions.png` : prix total et puissance maximale des cinq solutions
  les moins coûteuses couvrant la consommation en continu.
- `orbites_3d.png` : trajectoires de la constellation, la Lune et les satellites
  actifs à la fin de la simulation.
- `simulation_lunaire.xlsx` : résumé, données temporelles, suivi par satellite
  à   intervalles de 20 minutes (jour, heure, activité, position et énergie
  envoyée), détails au pas de simulation, étude des rendements, constellations
  testées et classement des cinq solutions économiques.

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
ignorés par Git, comme `.venv/`, ne sont pas envoyés. Les graphiques et le
classeur de l'expérience de référence dans `output/` sont suivis par Git ;
[leur documentation](output/README.md) précise les paramètres utilisés.
