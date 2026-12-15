# Quel opérateur chez moi ?

On rentre une adresse, l'appli retourne quel opérateur mobile capte le mieux à cet endroit parmi Orange, SFR, Bouygues Telecom ou Free.

Elle ne se base pas sur la pub des opérateurs, mais sur des données publiques : les antennes déclarées à l'ANFR, les tests faits sur le terrain par l'Arcep (pages web, vidéo, débit), et les cartes de couverture officielles.

> Projet réalisé en binôme dans le cadre du cours d'Ingénierie du code, M2 MoSEF, Université Paris 1 Panthéon-Sorbonne.

## Table des matières

1. [Fonctionnalités](#fonctionnalités)
2. [Lancer l'appli avec Docker](#lancer-lappli-avec-docker)
3. [Lancer l'appli sans Docker](#lancer-lappli-sans-docker)
4. [Comment ça marche](#comment-ça-marche)
5. [Les données](#les-données)
6. [L'architecture](#larchitecture)
7. [Tests, CI/CD et supervision](#tests-cicd-et-supervision)
8. [Limites](#limites)
9. [Équipe](#équipe)

---

## Fonctionnalités

- **Recherche par adresse**, avec des suggestions pendant la frappe.
- **Verdict** : l'opérateur à choisir à cette adresse, et son avance sur le deuxième.
- **Classement des 4 opérateurs** : un score sur 100, avec le détail des points, le débit, les tests réussis, la couverture 4G et l'antenne la plus proche.
- **Carte interactive** des antennes 4G et 5G à moins d'1 km, à filtrer par opérateur.
- **Conseil pour payer moins cher** : la marque moins chère qui utilise le même réseau (Sosh, RED by SFR, B&You).
- **Lien partageable** : l'adresse recherchée est gardée dans l'URL.
- **Données à jour** : un pipeline vérifie chaque jour si de nouvelles données sont publiées.

---

## Lancer l'appli avec Docker

1. Prérequis : [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé et lancé.
2. Dans un terminal :
   ```bash
   docker run -p 8501:8501 -v bmo_data:/app/data raoufrhm/best-mobile-operator:latest
   ```
3. Ouvrir **http://localhost:8501** dans un navigateur.
4. Pour arrêter l'appli : `Ctrl + C`.

Il n'y a rien d'autre à télécharger : les données déjà préparées (~27 Mo) sont dans l'image. Le volume `bmo_data` garde les mises à jour du pipeline d'un lancement à l'autre.

---

## Lancer l'appli sans Docker

1. Prérequis : Git et **[uv](https://docs.astral.sh/uv/)**, l'outil qui gère l'environnement Python du projet. Pas besoin d'installer Python : uv télécharge lui-même Python 3.14 s'il manque.

   | Système | Où taper les commandes | Installer uv |
   |---|---|---|
   | Windows | **Git Bash** (installé avec [Git](https://git-scm.com)), pas PowerShell | Dans PowerShell, une fois : `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
   | Mac | Terminal | `curl -LsSf https://astral.sh/uv/install.sh \| sh` (ou `brew install uv`) |
   | Linux (Ubuntu, Debian) | Terminal | `curl -LsSf https://astral.sh/uv/install.sh \| sh`, et `sudo apt install git curl unzip` |

2. Cloner le dépôt et entrer dans le dossier :
   ```bash
   git clone https://github.com/raoufRahmani/Best-mobile-operator.git
   cd Best-mobile-operator
   ```
3. Installer les librairies dans `.venv` (une seule fois) :
   ```bash
   bash install.sh
   ```
4. Lancer l'appli et le pipeline :
   ```bash
   bash run.sh
   ```
5. La page s'ouvre toute seule dans le navigateur (**http://localhost:8501**). Sur un serveur sans écran, aller sur `http://<adresse du serveur>:8501`.
6. Pour arrêter l'appli : `Ctrl + C`.

**Bon à savoir**
- Port déjà utilisé : `PORT=8600 bash run.sh`.
- Ajouter une librairie : `uv add <nom>`, puis commiter `pyproject.toml` et `uv.lock` (les versions exactes).

---

## Comment ça marche

1. L'adresse devient un point GPS, grâce à l'API Adresse de l'État.
2. On regarde ce qu'il y a autour, pour chacun des 4 opérateurs :
   - les antennes 4G et 5G à moins d'1 km, et la distance de la plus proche (ANFR) ;
   - les tests réalisés par l'Arcep à moins de 2 km : taux de réussite (page web chargée en moins de 10 s, vidéo de qualité correcte) et débit ;
   - le niveau de couverture 4G annoncé à cette adresse précise (cartes Arcep).
3. Chaque critère devient une note de 0 à 1, puis on fait une moyenne pondérée :

| Critère | Poids | Source |
|---|---|---|
| Couverture 4G officielle | 30 % | Arcep |
| Tests réussis autour de l'adresse | 30 % | Arcep |
| Débit mesuré | 20 % | Arcep |
| Antennes 5G rapide (3500 MHz) à moins d'1 km | 10 % | ANFR |
| Distance à l'antenne la plus proche | 10 % | ANFR |

**Un détail important** : l'Arcep n'a fait des tests que dans 1 647 communes (mesures 2026). Quand il y a peu de tests près de l'adresse, on ne leur fait pas aveuglément confiance : on les mélange avec la moyenne générale, et plus il y a de tests, plus le local pèse. Sans ça, un seul test raté pouvait suffire à faire perdre un opérateur.

---

## Les données

Toutes les données sont ouvertes, et elles sont récupérées automatiquement via l'API de [data.gouv.fr](https://www.data.gouv.fr) :

| Source | Contenu | Mise à jour |
|---|---|---|
| [ANFR – Installations radioélectriques](https://www.data.gouv.fr/datasets/donnees-sur-les-installations-radioelectriques-de-plus-de-5-watts-1) | Position, opérateur et technologie de chaque antenne | Mensuelle |
| [Arcep – Mon Réseau Mobile](https://www.data.gouv.fr/datasets/mon-reseau-mobile) | Mesures de qualité de service + cartes de couverture 4G | Annuelle / trimestrielle |
| [API Adresse (IGN)](https://geoservices.ign.fr/documentation/services/services-geoplateforme/geocodage) | Adresse → coordonnées GPS | En direct |

---

## L'architecture

```
pipeline/extraction.sh  →  pipeline/clean.py  →  data/  →  webapp/app.py
   (télécharger)           (nettoyer)        (27 Mo)     (le site)
```

```
├── install.sh        installe tout dans .venv avec uv, une seule fois après le clone
├── pyproject.toml    les librairies du projet (uv) ; uv.lock fige leurs versions exactes
├── bin/              trouver_python.sh : trouve le Python de .venv (Windows, Mac, Linux)
├── run.sh            lance tout : le pipeline en boucle (arrière-plan) + l'appli
├── config.py         la configuration : adresses des sources, chemins, port
├── pipeline/         préparer les données (toutes les 24 h)
│   ├── extraction.sh   télécharge en bash (curl) seulement les nouvelles versions
│   ├── grille.py       la partie Python de l'extraction de la couverture (.7z → grille)
│   ├── clean.py        nettoie → data/*.csv.gz, puis supprime le brut
│   ├── couverture.py   cartes de couverture (3 Go) → grille de 100 m (21 Mo)
│   └── archive.py      range l'ancienne version des fichiers dans archived/
├── webapp/           l'appli web (Flask)
│   ├── app.py          la page + les routes /api/...
│   ├── adresse.py      adresse → GPS
│   ├── antennes_proches.py, score.py   le calcul du verdict
│   └── templates/, static/             HTML, CSS, JS
├── data/             les données préparées (dans le dépôt)
├── log/              les logs : un par passage du pipeline + webapp.log
├── archived/         les anciennes versions de data/
├── tests/            les tests automatiques (pytest)
├── .github/workflows/ la CI/CD : tests + image Docker à chaque push
└── Dockerfile        emballe le tout dans une image Docker
```

`pipeline/` et `webapp/` ont chacun leur README, qui détaille leurs fichiers. L'appli recharge les données toute seule quand le pipeline les met à jour.

Pour comprendre les données : [`01_exploration.ipynb`](01_exploration.ipynb) (la première exploration, faite avant d'écrire `clean.py`) et [`DICTIONNAIRE_DONNEES.md`](DICTIONNAIRE_DONNEES.md) (chaque source, colonne et code, et le détail du score).

---

## Tests, CI/CD et supervision

```bash
uv run pytest
```
Les tests (`tests/`) vérifient les calculs (distance, positions ANFR, grille de couverture, lissage des mesures, poids du score) et l'appli (page, `/sante`, `/api/score`). Ils n'ont pas besoin d'Internet, l'API Adresse est remplacée par une fausse. pytest est installé par `bash install.sh` (groupe `dev` de `pyproject.toml`).

**CI/CD (GitHub Actions, `.github/workflows/ci.yml`)** : à chaque push sur `master`, GitHub
1. lance les tests ;
2. s'ils passent, construit l'image Docker, la démarre et vérifie qu'elle répond sur `/sante` ;
3. publie l'image sur Docker Hub, seulement si le secret `DOCKERHUB_TOKEN` est configuré (GitHub -> Settings -> Secrets and variables -> Actions).

Le résultat est visible dans l'onglet **Actions** du dépôt.

**Supervision** : `/sante` répond `{"statut": "ok"}` si l'appli tourne et que ses 3 fichiers de données sont là (sinon code 503). Docker l'appelle toutes les 30 s (`HEALTHCHECK` du `Dockerfile`) : `docker ps` affiche `healthy` ou `unhealthy`.

---

## Limites

- Les cartes de couverture de l'Arcep ne couvrent que la **4G**. La 5G est évaluée à partir des antennes.
- Les mesures Arcep couvrent 1 647 communes : ailleurs, le score s'appuie surtout sur les antennes et la couverture.
- La France d'outre-mer n'est pas prise en compte.
- Le résultat est une **estimation** : il ne remplace pas un test sur place avec son propre téléphone.

---

## Équipe

Projet réalisé par **Aya WIFAK** et **Abderraouf RAHMANI**.

Image Docker : [raoufrhm/best-mobile-operator](https://hub.docker.com/r/raoufrhm/best-mobile-operator)
