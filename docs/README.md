# Documentation générale

## Objectif

Le projet évalue une constellation de satellites miroirs qui pourrait fournir
de l'énergie à un site du pôle Sud lunaire. Il simule la visibilité et
l'éclairement des satellites, les compare à une consommation constante de base
de 200 kW, étudie différents rendements puis cherche le plus petit nombre de
satellites couvrant cette demande.

Il s'agit d'un modèle exploratoire, pas d'une preuve de faisabilité technique.
La consommation constante de 200 kW est une hypothèse de travail, pas une
mesure de la demande d'une base réelle. Le schéma indique des miroirs de 40 ×
40 m, de réflectivité 85 %, et 602 m² de panneaux à 332 W/m². Le modèle prend
en compte l'incidence optique et une efficacité PV `332 / 1361`; la puissance
nominale de 199,864 kW est rapportée, mais aucun plafond global n'est appliqué,
conformément au choix demandé. La dispersion du faisceau, les perturbations
orbitales, le relief, les contraintes mécaniques et le stockage ne sont pas
représentés. Un déficit de puissance n'est donc pas compensé par une batterie.

## Hypothèses et calculs

- Orbites circulaires polaires à 1 000 km d'altitude autour d'une Lune sphérique.
- Deux plans, orientés par des RAAN de 0° et 90°. Les satellites sont répartis
  aussi uniformément que possible ; le second plan reçoit un décalage de phase.
- Durée par défaut : 28 jours, avec un échantillon toutes les 300 secondes.
- Irradiance : 1 361 W/m² ; surface de miroir : 1 600 m².
- Réflectivité des miroirs : 85 %. Le miroir est supposé orienté pour renvoyer
  la lumière solaire vers le site.
- Le panneau PV suit le satellite actif à l'élévation la plus élevée. Son
  incidence est prise en compte dans la puissance, et son azimut/son inclinaison
  conseillés sont exportés.
- Efficacité PV estimée à `332 / 1361`; la puissance nominale du champ est
  `602 × 332 = 199 864 W`, affichée sans être utilisée comme limite.
- Un satellite contribue s'il est éclairé et visible depuis le pôle Sud à une
  élévation d'au moins 15°.
- La base consomme 200 kW en continu par défaut. La valeur peut être changée
  par l'option `--base-load-kw`.
- Le miroir est idéalement orienté pour renvoyer le flux solaire vers le site ;
  le calcul tient compte de l'incidence et d'une réflectivité de 85 %.
- Le panneau suit le satellite actif à l'élévation la plus élevée. Son
  incidence est prise en compte et le classeur fournit l'azimut et l'inclinaison
  conseillés.
- L'efficacité PV vaut `332 / 1361`. Le rendement global configurable, entre
  0 et 1, multiplie ensuite la puissance calculée. Les 602 m² à 332 W/m²
  représentent une puissance nominale de 199,864 kW, affichée mais non imposée
  comme plafond total.
- Par satellite actif, avant le rendement global :
  `P = irradiance × miroir × réflectivité × cos(incidence miroir) ×
  cos(incidence panneau) × efficacité PV`.
- L'énergie entre deux instants est intégrée par la méthode des trapèzes.

Le modèle calcule aussi l'énergie consommée, le bilan de puissance instantané
et la proportion d'échantillons où la production couvre la demande. Le balayage
de rendement teste chaque valeur entière de 1 à 100 %. Pour chaque valeur, le
modèle cherche la plus petite constellation dont la puissance couvre la charge
à tous les échantillons. Le critère de continuité dépend donc du pas de temps
et de la durée simulée.

## Installation et lancement

Depuis la racine du dépôt :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Options principales :

```bash
python main.py --days 28 --step-seconds 300 --satellites 8 \
  --base-load-kw 200 --max-satellites 128 --output-dir output
```

- `--satellites` choisit la constellation détaillée dans les séries temporelles.
- `--base-load-kw` règle la consommation constante de la base.
- `--max-satellites` borne la recherche du minimum. La recherche s'arrête plus
  tôt si elle a trouvé un minimum pour chacun des 100 rendements.
- Si un rendement n'a pas de solution dans la limite testée, le classeur
  l'indique comme `>` cette limite.

## Fichiers générés

Le dossier `output/` contient cinq graphiques PNG et un classeur Excel.
Le classeur présente la simulation choisie, le suivi des satellites par
intervalles de 20 minutes, les séries détaillées au pas de simulation, le
balayage de rendement et les constellations candidates.
Les fichiers correspondant à l'expérience de référence sont suivis par Git ;
[`output/README.md`](../output/README.md) indique la commande et les paramètres
utilisés. Les autres fichiers éventuels dans `output/` restent ignorés.

## Architecture et documentation par fichier

| Fichier | Responsabilité | Documentation |
|---|---|---|
| [`GUIDE_INSTALLATION.md`](../GUIDE_INSTALLATION.md) | Installation de Python, des dépendances et lancement | Guide pas à pas |
| [`main.py`](../main.py) | Interface de commande et orchestration | [main.md](main.md) |
| [`push.sh`](../push.sh) | Tests, commit et push interactifs | [push.md](push.md) |
| [`lunar_power/__init__.py`](../lunar_power/__init__.py) | Marque le paquet Python | [package.md](package.md) |
| [`lunar_power/config.py`](../lunar_power/config.py) | Constantes, configuration et répartition orbitale | [config.md](config.md) |
| [`lunar_power/simulation.py`](../lunar_power/simulation.py) | Positions, visibilité, éclairage, puissance et énergie | [simulation.md](simulation.md) |
| [`lunar_power/efficiency.py`](../lunar_power/efficiency.py) | Balayages de rendement et de nombre de satellites | [efficiency.md](efficiency.md) |
| [`lunar_power/economics.py`](../lunar_power/economics.py) | Classement des solutions réalisables selon leur prix et leur puissance | [economics.md](economics.md) |
| [`lunar_power/excel.py`](../lunar_power/excel.py) | Export des résultats Excel | [excel.md](excel.md) |
| [`lunar_power/plot.py`](../lunar_power/plot.py) | Graphiques PNG | [plot.md](plot.md) |
| [`tests/test_simulation.py`](../tests/test_simulation.py) | Tests des invariants et des balayages | [tests.md](tests.md) |
| [`tests/test_economics.py`](../tests/test_economics.py) | Vérification du classement des solutions économiques | [tests.md](tests.md) |
| [`tests/test_excel.py`](../tests/test_excel.py) | Vérification du classeur et de ses lignes 20 min | [tests.md](tests.md) |
| [`tests/test_plot.py`](../tests/test_plot.py) | Vérification du graphique orbital 3D | [tests.md](tests.md) |
| [`requirements.txt`](../requirements.txt) | Dépendances Python | [requirements.md](requirements.md) |
| [`.gitignore`](../.gitignore) | Exclusions locales du dépôt | [gitignore.md](gitignore.md) |

## Tests

```bash
python -m unittest discover -s tests -v
```
