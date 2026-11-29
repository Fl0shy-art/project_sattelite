# Tests du projet

## Rôle

Les tests de simulation vérifient les invariants du modèle et les résultats
des analyses, sans créer les livrables dans `output/`. Des tests séparés
valident les exports Excel et PNG dans des répertoires temporaires.

Les tests couvrent :

- le rayon constant des orbites circulaires ;
- l'absence de puissance pour un satellite non actif ;
- l'intégration de l'énergie et sa monotonie ;
- la validation du pas temporel ;
- la prise en charge d'un nombre variable de satellites ;
- la conservation des phases de la constellation historique à huit satellites ;
- le balayage complet des rendements ;
- la consommation constante, l'énergie consommée et le bilan de puissance ;
- le regroupement des positions, angles et de l'énergie par intervalles de 20
  minutes dans `test_excel.py` ;
- le rendu du graphique orbital 3D dans `test_plot.py` ;
- la recherche d'un minimum de satellites couvrant la consommation.
- le prix par satellite, le rendement minimal des solutions réalisables et leur
  classement ;
- l'export du tableau économique et du graphique des cinq meilleures solutions.

Exécution :

```bash
python -m unittest discover -s tests -v
```
