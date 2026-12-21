# Quel opérateur chez moi ?

[![CI](https://github.com/raoufRahmani/Best-mobile-operator/actions/workflows/ci.yml/badge.svg)](https://github.com/raoufRahmani/Best-mobile-operator/actions/workflows/ci.yml)

On rentre une adresse, l'appli retourne quel opérateur mobile capte le mieux à cet endroit parmi Orange, SFR, Bouygues Telecom ou Free.

**Le problème** : quand on déménage ou qu'on change de forfait, il est difficile de savoir quel réseau choisir, car chaque opérateur met en avant le sien. Des données publiques permettent de les comparer, mais elles sont dispersées entre plusieurs sites et difficiles à lire. L'appli les réunit et donne un verdict clair, adresse par adresse.

Elle ne se base pas sur la pub des opérateurs, mais sur des données publiques : les antennes déclarées à l'ANFR, les tests faits sur le terrain par l'Arcep, et les cartes de couverture officielles.

> Dans le cadre d'un projet en cours d'Ingénierie du code, M2 MoSEF, Université Paris 1 Panthéon-Sorbonne.

---

## Table des matières

1. [Lancer l'appli](#lancer-lappli)
   - [En ligne de commande (bash)](#a-en-ligne-de-commande-bash)
   - [Avec Docker](#b-avec-docker)
2. [Tests, CI/CD et supervision](#tests-cicd-et-supervision)
3. [Comment ça marche](#comment-ça-marche)
4. [Les données](#les-données)
5. [L'architecture](#larchitecture)
6. [Périmètre](#périmètre)
7. [Licence](#licence)
8. [Auteurs](#auteurs)

---

## Lancer l'appli

### A. En ligne de commande (bash)

/!\ AVANT il faut Git et **[uv](https://docs.astral.sh/uv/)**, l'outil qui gère l'environnement Python du projet. Pas besoin d'installer Python car uv télécharge lui-même Python 3.14 s'il manque.

| Système | Où taper les commandes | Installer uv |
|---|---|---|
| Windows | **Git Bash** (installé avec [Git](https://git-scm.com)), pas PowerShell | Dans PowerShell, une fois : `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Mac | Terminal | `curl -LsSf https://astral.sh/uv/install.sh \| sh` (ou `brew install uv`) |
| Linux (Ubuntu, Debian) | Terminal | `curl -LsSf https://astral.sh/uv/install.sh \| sh`, et `sudo apt install git curl unzip` |

**Puis lancer l'appli :**

```bash
git clone https://github.com/raoufRahmani/Best-mobile-operator.git
cd Best-mobile-operator
bash install.sh     # une seule fois : uv crée l'environnement .venv et y installe les librairies
bash run.sh         # lance l'appli + le pipeline
```

La page s'ouvre toute seule dans le navigateur (**http://localhost:8501**). Sur un serveur sans écran, elle ne s'ouvre pas, il faut aller soi-même sur `http://<adresse du serveur>:8501`.

Port déjà utilisé ? `PORT=8600 bash run.sh`.

### B. Avec Docker

Il faut juste [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé et lancé.

```bash
docker run -p 8501:8501 -v bmo_data:/app/data raoufrhm/best-mobile-operator:latest
```

Puis ouvrir **http://localhost:8501**.

Les données préparées (~27 Mo) sont incluses dans l'image. Le volume `bmo_data` garde les mises à jour du pipeline d'un lancement à l'autre.

---

## Tests, CI/CD et supervision

```bash
uv run pytest
```
Les tests (`tests/`) vérifient les calculs et les routes de l'appli, sans Internet.

**CI/CD (GitHub Actions, `.github/workflows/ci.yml`)** : à chaque push sur `master`, GitHub
1. lance les tests ;
2. s'ils passent, construit l'image Docker, la démarre et vérifie qu'elle répond sur `/sante` ;
3. publie l'image sur Docker Hub.

Le résultat est visible dans l'onglet **Actions** du dépôt.

**Supervision** : `/sante` répond `{"statut": "ok"}` si l'appli tourne et que ses 3 fichiers de données sont là (sinon code 503). Docker l'appelle toutes les 30 s (`HEALTHCHECK` du `Dockerfile`) : `docker ps` affiche `healthy` ou `unhealthy`.

---

## Comment ça marche

1. L'adresse devient un point GPS, grâce à l'API Adresse de l'État.
2. On regarde ce qu'il y a autour, pour chacun des 4 opérateurs :
   - les antennes 4G et 5G à moins d'1 km, et la distance de la plus proche (ANFR) ;
   - les tests réalisés par l'Arcep à moins de 2 km : taux de réussite (page web chargée en moins de 10 s, vidéo de qualité correcte) et débit ;
   - le niveau de couverture 4G annoncé à cette adresse précise (cartes Arcep).
3. Chaque critère devient une note de 0 à 1, puis on fait une moyenne pondérée :

| Critère | Poids | Note maximale (1) | Source |
|---|---|---|---|
| Couverture 4G officielle | 30 % | « Très bonne couverture » | Arcep |
| Tests réussis autour de l'adresse | 30 % | 100 % de tests réussis | Arcep |
| Débit mesuré | 20 % | 300 Mb/s ou plus (un quart des tests Arcep) | Arcep |
| Antennes 5G rapide (3500 MHz) à moins d'1 km | 10 % | 10 antennes ou plus | ANFR |
| Distance à l'antenne la plus proche | 10 % | au pied de l'antenne (0 à 3 km ou plus) | ANFR |

Les seuils sont fixes : un opérateur n'est pas noté par rapport aux trois autres. Un score proche de 100 veut donc dire un réseau vraiment excellent, pas seulement « le meilleur des quatre ».

/!\ Un détail important : l'Arcep n'a fait des tests que dans 1 647 communes (mesures 2026). Quand il y a peu de tests près de l'adresse, on ne leur fait pas aveuglément confiance : on les mélange avec la moyenne générale, et plus il y a de tests, plus le local pèse. Sans ça, un seul test raté pouvait suffire à faire perdre un opérateur.

---

## Les données

Toutes les données sont ouvertes. Le pipeline repère les nouvelles versions des antennes et des mesures avec l'API de [data.gouv.fr](https://www.data.gouv.fr), et celles des cartes de couverture sur le [site de l'Arcep](https://data.arcep.fr). Les adresses sont converties en direct par l'API de l'IGN.

| Source | Contenu | Mise à jour |
|---|---|---|
| [ANFR – Installations radioélectriques](https://www.data.gouv.fr/datasets/donnees-sur-les-installations-radioelectriques-de-plus-de-5-watts-1) | Position, opérateur et technologie de chaque antenne | Mensuelle |
| [Arcep – Mon Réseau Mobile](https://www.data.gouv.fr/datasets/mon-reseau-mobile) | Mesures de qualité de service + cartes de couverture 4G | Annuelle / trimestrielle |
| [API Adresse (IGN)](https://geoservices.ign.fr/documentation/services/services-geoplateforme/geocodage) | Adresse → coordonnées GPS | En direct |

---

## L'architecture

![Architecture du projet : sources open data, pipeline (télécharger, nettoyer), data/, calcul du score, navigateur](docs/architecture.svg)

```
├── install.sh        installe les librairies
├── pyproject.toml    les librairies du projet (uv) ; uv.lock fige leurs versions exactes
├── bin/              trouver_python.sh : trouve le Python de .venv (Windows, Mac, Linux)
├── run.sh            lance tout : le pipeline en boucle (arrière-plan) + l'appli
├── config.py         la configuration : adresses des sources, chemins, port
├── pipeline/         préparer les données (toutes les 24 h, télécharge seulement les nouvelles versions)
├── webapp/           l'appli web (Flask)
├── data/             les données préparées (dans le dépôt)
├── log/              les logs : un par passage du pipeline + webapp.log
├── archived/         les anciennes versions de data/
├── tests/            les tests automatiques (pytest)
├── .github/workflows/ la CI/CD
└── Dockerfile        emballe le tout dans une image Docker
```

`pipeline/` et `webapp/` ont chacun leur README, qui détaille leurs fichiers. L'appli recharge les données toute seule quand le pipeline les met à jour.

---

## Périmètre

- **Zone** : France métropolitaine.
- **Opérateurs** : Orange, SFR, Bouygues Telecom et Free.
- **Technologies** : la 4G est évaluée avec les cartes de couverture et les antennes, la 5G avec les antennes.
- **Communes sans mesures Arcep** : le score s'appuie sur la moyenne nationale, les antennes et la couverture.
- **Résultat** : une estimation à l'adresse, calculée à partir de données publiques.

---

## Licence

- **Code** : licence MIT (voir [LICENSE](LICENSE)).
- **Données** : ANFR, Arcep et IGN, publiées sous [Licence Ouverte (Etalab)](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Les fichiers de `data/` en sont des versions préparées.

---

## Auteurs

- Aya WIFAK
- Abderraouf RAHMANI

Image Docker : [raoufrhm/best-mobile-operator](https://hub.docker.com/r/raoufrhm/best-mobile-operator)
