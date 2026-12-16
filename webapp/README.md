# webapp — l'appli web

Le but : à partir d'une adresse, comparer Orange, SFR, Bouygues et Free, et afficher le verdict.
Lit les fichiers préparés par le pipeline (`data/`) et les relit tout seul quand ils changent.

| Fichier | Rôle |
|---|---|
| `app.py` | Flask : la page (`/`), les suggestions d'adresses (`/api/adresses`), le verdict (`/api/score`) |
| `adresse.py` | Adresse → coordonnées GPS (API Adresse de l'IGN) |
| `antennes_proches.py` | Antennes à moins d'1 km, tests Arcep à moins de 2 km (lissés avec la moyenne nationale) |
| `score.py` | Combine tout en un score sur 100 et un verdict |
| `templates/index.html` | La page |
| `static/style.css`, `static/app.js` | Le design (mode sombre ou clair, au choix avec le bouton soleil / lune) et l'interactivité (carte Leaflet) |

Liens directs : `/?adresse=8 rue du Port, Nanterre` lance la recherche tout de suite, `/?theme=clair` ouvre la page en mode clair (les deux se combinent avec `&`).

## Lancement

Automatique avec `bash run.sh` : port 8501, la page s'ouvre toute seule, log dans `log/webapp.log`.

À la main, **depuis la racine du projet**, avec le Python de `.venv` (`.venv/bin/python` sous Mac et Linux, `.venv/Scripts/python` sous Windows) à la place de `python` :

```bash
python -m webapp.app
```
