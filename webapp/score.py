import pandas as pd
from config import SITES, MESURES
from webapp.adresse import geocoder
from webapp.antennes_proches import antennes_autour, mesures_autour
from pipeline.couverture import couverture_autour

POINTS_COUVERTURE = {"Très bonne couverture": 1, "Bonne couverture": 0.66, "Couverture limitée": 0.33}
POIDS = {"note_couverture": 0.3, "note_reussite": 0.3, "note_debit": 0.2,
         "note_5g": 0.1, "note_proximite": 0.1}
# Les seuils de la note maximale : fixes, pour qu'un opérateur ne soit pas noté par rapport aux 3 autres
# (sinon le premier avait presque toujours 100 sur ces critères, même avec un réseau moyen)
DEBIT_MAX = 300       # Mb/s : un quart des tests Arcep dépassent ce débit (la moitié dépasse 150)
ANTENNES_5G_MAX = 10  # antennes 5G 3,5 GHz à moins d'1 km
DISTANCE_ZERO = 3     # km : la note de distance vaut 1 au pied de l'antenne et 0 à 3 km ou plus


def score_adresse(adresse, sites, mesures):
    """Adresse -> (lieu, tableau des 4 opérateurs trié du meilleur au moins bon)."""
    lieu = geocoder(adresse)
    if lieu is None:
        return None, None
    lat, lon = lieu["latitude"], lieu["longitude"]

    # 1) On rassemble tout dans un seul tableau (1 ligne par opérateur)
    tableau = antennes_autour(sites, lat, lon).join(mesures_autour(mesures, lat, lon))
    tableau["couverture_4g"] = pd.Series(couverture_autour(lat, lon))

    # 2) Chaque critère devient une note entre 0 et 1
    tableau["note_couverture"] = tableau["couverture_4g"].map(POINTS_COUVERTURE).fillna(0)
    tableau["note_reussite"] = tableau["taux_ajuste"] / 100
    tableau["note_debit"] = (tableau["debit_ajuste"] / DEBIT_MAX).clip(upper=1).fillna(0)
    tableau["note_5g"] = (tableau["nb_sites_5g_3500"] / ANTENNES_5G_MAX).clip(upper=1)
    tableau["note_proximite"] = (1 - tableau["plus_proche_km"] / DISTANCE_ZERO).clip(lower=0).fillna(0)

    # 3) Score = moyenne pondérée des notes
    tableau["score"] = sum(poids * tableau[note] for note, poids in POIDS.items()).round(2)

    # 4) Classement : par score ; à score égal, par les mesures réelles (tests réussis, puis débit),
    #    arrondis comme à l'écran (sinon l'égalité était départagée par l'ordre alphabétique)
    tableau["taux_arrondi"] = tableau["taux_ajuste"].round()
    tableau = tableau.sort_values(["score", "taux_arrondi", "debit_ajuste"], ascending=False, na_position="last")
    return lieu, tableau.drop(columns="taux_arrondi")


if __name__ == "__main__":
    sites = pd.read_csv(SITES, dtype={"site_id": str, "code_insee": str},
                        parse_dates=["date_service"])
    mesures = pd.read_csv(MESURES)

    lieu, tableau = score_adresse("8 rue du port nanterre", sites, mesures)
    print(lieu["adresse"])
    print(tableau[["couverture_4g", "taux_ajuste", "debit_ajuste",
                   "nb_sites_5g_3500", "plus_proche_km", "score"]])
    print("\nVerdict :", tableau.index[0])