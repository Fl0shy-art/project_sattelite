# Guide d'installation

Ce guide décrit les outils requis et les étapes pour installer le projet et
lancer la simulation. Les commandes sont à exécuter depuis un terminal.

## Outils nécessaires

- **Python 3** : version 3.10 ou plus récente recommandée.
- **pip** : installe les bibliothèques Python. Il est fourni avec les
  installations récentes de Python.
- **Git** : facultatif si tu télécharges le dépôt sous forme d'archive ZIP ;
  nécessaire pour le cloner et récupérer facilement les mises à jour.
- **Un terminal** : PowerShell ou Invite de commandes sous Windows, Terminal
  sous macOS ou Linux.

Les bibliothèques du projet sont installées par pip à partir de
[`requirements.txt`](requirements.txt) :

- **NumPy** pour les calculs numériques ;
- **Matplotlib** pour créer les graphiques ;
- **openpyxl** pour produire le classeur Excel.

Il n'est pas nécessaire d'installer ces bibliothèques séparément. Un tableur
comme Excel ou LibreOffice Calc est facultatif et sert uniquement à ouvrir le
fichier `.xlsx` généré.

## Étape 1 — Installer Python

Télécharge Python depuis [python.org/downloads](https://www.python.org/downloads/)
et installe Python 3.10 ou une version plus récente.

- **Windows** : pendant l'installation, coche **Add python.exe to PATH** si
  cette option est proposée. Vérifie ensuite dans PowerShell :

  ```powershell
  py --version
  ```

- **macOS** : installe Python depuis le site officiel, puis vérifie dans
  Terminal :

  ```bash
  python3 --version
  ```

- **Ubuntu / Debian** : installe Python, pip et le module d'environnements
  virtuels avec le gestionnaire de paquets :

  ```bash
  sudo apt update
  sudo apt install python3 python3-pip python3-venv git
  python3 --version
  ```

Sur d'autres distributions Linux, utilise le gestionnaire de paquets de la
distribution pour installer Python 3, pip et `venv`.

## Étape 2 — Récupérer le projet

Avec Git installé, clone le dépôt :

```bash
git clone https://github.com/Fl0shy-art/project_sattelite.git
cd project_sattelite
```

Sinon, télécharge l'archive ZIP du dépôt depuis GitHub, décompresse-la, puis
ouvre un terminal dans le dossier décompressé. Vérifie que ce dossier contient
`main.py` et `requirements.txt`.

## Étape 3 — Créer un environnement Python isolé

Un environnement virtuel garde les dépendances du projet séparées des autres
installations Python.

- **Windows PowerShell** :

  ```powershell
  py -3 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```

- **Windows Invite de commandes** :

  ```bat
  py -3 -m venv .venv
  .\.venv\Scripts\activate.bat
  ```

- **macOS / Linux** :

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

Une fois l'environnement activé, le nom `(.venv)` apparaît généralement au
début de l'invite du terminal.

## Étape 4 — Installer les dépendances

Dans le terminal où l'environnement virtuel est activé, lance :

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Cette étape installe NumPy, Matplotlib, openpyxl et leurs dépendances.

## Étape 5 — Lancer la simulation

Depuis la racine du dépôt, exécute :

```bash
python main.py
```

La simulation utilise les paramètres par défaut du projet. Pour lancer
l'expérience de référence avec les paramètres explicités :

```bash
python main.py --days 28 --step-seconds 300 --satellites 8 \
  --base-load-kw 200 \
  --max-satellites 128 --output-dir output
```

Les graphiques PNG et le classeur Excel sont écrits dans `output/`. Consulte
[`output/README.md`](output/README.md) pour le détail de ces fichiers.

## Vérifier l'installation

Pour exécuter les tests du projet :

```bash
python -m unittest discover -s tests -v
```

Pour quitter l'environnement virtuel après utilisation :

```bash
deactivate
```
