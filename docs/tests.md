# `tests/test_simulation.py`

## Rôle

Vérifie les invariants du modèle et les résultats des analyses, sans créer de
fichiers graphiques ou Excel.

Les tests couvrent :

- le rayon constant des orbites circulaires ;
- l'absence de puissance pour un satellite non actif ;
- l'intégration de l'énergie et sa monotonie ;
- la validation du pas temporel ;
- la prise en charge d'un nombre variable de satellites ;
- la conservation des phases de la constellation historique à huit satellites ;
- le balayage complet des rendements ;
- la consommation constante, l'énergie consommée et le bilan de puissance ;
- la recherche d'un minimum de satellites couvrant la consommation.

Exécution :

```bash
python -m unittest discover -s tests -v
```
