# Résultats de l’expérience de référence

Les fichiers de ce dossier ont été produits avec les paramètres de base de
l’expérience, en lançant cette commande depuis la racine du dépôt :

```bash
python main.py --days 28 --step-seconds 300 --satellites 8 \
  --base-load-kw 200 \
  --max-satellites 128 --output-dir output
```

La simulation porte donc sur 28 jours, avec un pas de 300 secondes, une
constellation de 8 satellites et une charge constante de 200 kW. La recherche
des constellations utilise une limite de 128 satellites.

## Fichiers

- `production_lunaire.png` : puissance produite et énergie cumulée.
- `rendement_vs_puissance.png` : puissance minimale et moyenne selon le
  rendement global.
- `nombre_satellites_vs_rendement.png` : nombre minimal de satellites selon le
  rendement.
- `top_5_solutions.png` : solutions les moins coûteuses couvrant la demande.
- `orbites_3d.png` : orbites et satellites actifs à la fin de la simulation.
- `simulation_lunaire.xlsx` : résumé des résultats, séries temporelles,
  détails par satellite, étude des rendements et constellations testées.

Le classeur contient également les paramètres de simulation utilisés. Pour
reproduire ces fichiers, installe les dépendances indiquées dans
[`requirements.txt`](../requirements.txt), puis relance la commande ci-dessus.
