"""Axe 7 (Manar) : profils de collisions (DS 7.1) et présence policière (DS 7.2)."""
import csv
import math
from functools import lru_cache
from pathlib import Path

from . import predicteur

DATA_DIR = Path(__file__).resolve().parent / "data"

FORCES = {1: "Metropolitan Police (Londres)", 3: "Cumbria", 4: "Lancashire", 5: "Merseyside",
          6: "Greater Manchester", 7: "Cheshire", 10: "Northumbria", 11: "Durham", 12: "North Yorkshire",
          13: "West Yorkshire", 14: "South Yorkshire", 16: "Humberside", 17: "Cleveland", 20: "West Midlands",
          21: "Staffordshire", 22: "West Mercia", 23: "Warwickshire", 30: "Derbyshire", 31: "Nottinghamshire",
          32: "Lincolnshire", 33: "Leicestershire", 34: "Northamptonshire", 35: "Cambridgeshire", 36: "Norfolk",
          37: "Suffolk", 40: "Bedfordshire", 41: "Hertfordshire", 42: "Essex", 43: "Thames Valley",
          44: "Hampshire", 45: "Surrey", 46: "Kent", 47: "Sussex", 48: "City of London",
          50: "Devon et Cornouailles", 52: "Avon et Somerset", 53: "Gloucestershire", 54: "Wiltshire",
          55: "Dorset", 60: "Pays de Galles du Nord", 61: "Gwent", 62: "Pays de Galles du Sud",
          63: "Dyfed-Powys", 99: "Police Scotland"}
JOURS = {1: "Dimanche", 2: "Lundi", 3: "Mardi", 4: "Mercredi", 5: "Jeudi", 6: "Vendredi", 7: "Samedi"}
ROUTES = {"1": "Rond-point", "2": "Sens unique", "3": "Chaussées séparées", "6": "Chaussée unique", "7": "Bretelle"}
JONCTIONS = {"0": "Hors intersection", "13": "Intersection en T", "16": "Carrefour",
             "17": "Carrefour à plus de 4 branches", "18": "Sortie de propriété privée", "19": "Autre intersection"}
CLASSES = {"1": "Autoroute", "2": "Autoroute A(M)", "3": "Route A", "4": "Route B", "5": "Route C",
           "6": "Route non classée"}
VARIABLES = {"speed_limit": "Limitation de vitesse", "casualties_per_vehicle": "Victimes par véhicule",
             "log_vehicles": "Nombre de véhicules", "log_casualties": "Nombre de victimes",
             "latitude": "Latitude", "longitude": "Longitude", "hour_sin": "Heure", "hour_cos": "Heure",
             "is_weekend": "Week-end", "police_force_freq": "Force de police", "season": "Saison",
             "weather": "Météo", "light": "Luminosité", "road_surface": "Chaussée", "area": "Zone",
             "road_type_cat": "Type de route", "junction_detail_cat": "Intersection",
             "first_road_class_cat": "Classe de route"}


def lire(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return []
    with open(chemin, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def _barres(rows, cle, libelle=lambda c: c, ordre=None, tri=False):
    lignes = [{"code": r[cle], "libelle": libelle(r[cle]), "taux": float(r["taux_police"]), "n": int(r["n"])}
              for r in rows]
    if ordre:
        lignes.sort(key=ordre)
    if tri:
        lignes.sort(key=lambda l: l["taux"], reverse=True)
    for l in lignes:
        l["w"] = round(l["taux"], 1)          # échelle commune 0-100 %
        l["taux_fr"] = _fr(l["taux"])
        l["n_fr"] = _fr(l["n"], 0)
    return lignes


def _entier(c):
    return int(float(c))


CHAUSSEE = {"Sec": "sèche", "Mouillé": "mouillée", "Inondé": "inondée", "Gel / verglas": "verglacée",
            "Neige": "enneigée"}


@lru_cache(maxsize=1)
def donnees():
    d = {}

    # ----- DS 7.1 : profils
    prof = lire("ds71_clusters_profils.csv")
    d["profils"] = [{
        "id": int(p["cluster"]), "part": _fr(float(p["part_pct"])), "n": _fr(int(p["n"]), 0),
        "creneau": p["time_slot_dominant"], "creneau_pct": round(float(p["time_slot_dominant_pct"])),
        "lumiere": p["light_dominant"], "lumiere_pct": round(float(p["light_dominant_pct"])),
        "meteo": p["weather_dominant"], "meteo_pct": round(float(p["weather_dominant_pct"])),
        "chaussee": CHAUSSEE.get(p["road_surface_dominant"], p["road_surface_dominant"].lower()), "chaussee_pct": round(float(p["road_surface_dominant_pct"])),
        "zone": p["area_dominant"], "zone_pct": round(float(p["area_dominant_pct"])),
        "weekend": round(float(p["weekend_pct"])),
    } for p in prof]
    d["profils"].sort(key=lambda p: float(p["part"].replace(",", ".")), reverse=True)
    for i, p in enumerate(d["profils"], 1):
        p["num"] = i                       # numéro affiché : 1 = profil le plus fréquent

    sel = lire("ds71_selection_k.csv")
    if sel:
        k_ret = max((r for r in sel if 3 <= int(r["k"]) <= 8), key=lambda r: float(r["silhouette"]))["k"]
        d["choix_k"] = {"k": [int(r["k"]) for r in sel], "silhouette": [float(r["silhouette"]) for r in sel],
                        "db": [float(r["davies_bouldin"]) for r in sel], "retenu": int(k_ret)}
    vp = lire("ds71_acp_valeurs_propres.csv")
    if vp:
        vp = [r for r in vp if float(r["valeur_propre"]) > 0][:20]
        kaiser = sum(1 for r in vp if float(r["valeur_propre"]) > 1)
        d["acp"] = {"labels": [r["axe"] for r in vp], "vp": [float(r["valeur_propre"]) for r in vp],
                    "kaiser": kaiser, "cumul": _fr(float(vp[kaiser - 1]["cumul_pct"]))}

    pts = lire("ds71_clusters_echantillon.csv")
    d["points"] = [[round(float(r["latitude"]), 3), round(float(r["longitude"]), 3), int(r["cluster"])]
                   for i, r in enumerate(pts) if i % 3 == 0]

    # ----- DS 7.2 : facteurs de présence policière
    zone = {r["area"]: float(r["taux_police"]) for r in lire("agg_zone.csv")}
    d["zone"] = {"rural": _fr(zone.get("Rural", 0)), "urbain": _fr(zone.get("Urbain", 0))}
    tot = lire("agg_jour_semaine.csv")
    n_tot = sum(int(r["n"]) for r in tot)
    d["taux_global"] = _fr(sum(int(r["n"]) * float(r["taux_police"]) for r in tot) / n_tot) if n_tot else "-"
    d["n_total"] = _fr(n_tot, 0)

    d["victimes"] = _barres([r for r in lire("agg_nb_victimes.csv") if _entier(r["number_of_casualties"]) <= 6],
                            "number_of_casualties", lambda c: f"{_entier(c)} victime{'s' if _entier(c) > 1 else ''}")
    d["vehicules"] = _barres([r for r in lire("agg_nb_vehicules.csv") if _entier(r["number_of_vehicles"]) <= 6],
                             "number_of_vehicles", lambda c: f"{_entier(c)} véhicule{'s' if _entier(c) > 1 else ''}")
    d["vitesse"] = _barres(lire("agg_vitesse.csv"), "speed_limit", lambda c: f"{_entier(c)} mph")
    d["lumiere"] = _barres(lire("agg_lumiere.csv"), "light", tri=True)
    d["meteo"] = _barres(lire("agg_meteo.csv"), "weather", tri=True)
    d["surface"] = _barres(lire("agg_surface.csv"), "road_surface",
                           lambda c: CHAUSSEE.get(c, c).capitalize(), tri=True)
    d["jours"] = _barres(lire("agg_jour_semaine.csv"), "day_of_week", lambda c: JOURS[_entier(c)],
                         ordre=lambda l: (_entier(l["code"]) + 5) % 7)
    heure = lire("agg_heure.csv")
    d["heure"] = {"labels": [f"{_entier(r['hour'])} h" for r in heure],
                  "taux": [float(r["taux_police"]) for r in heure]}

    forces = [{"code": int(r["police_force"]), "nom": FORCES.get(int(r["police_force"]), r["police_force"]),
               "taux": float(r["taux_police"]), "n": int(r["n"]), "lat": float(r["lat"]), "lon": float(r["lon"])}
              for r in lire("agg_force_police.csv")]
    forces.sort(key=lambda f: f["taux"])
    for f in forces:
        f["taux_fr"] = _fr(f["taux"])
    d["forces"] = forces
    d["forces_bas"] = forces[:5]
    d["forces_haut"] = forces[::-1][:5]
    d["grille"] = [[float(r["lat"]), float(r["lon"]), float(r["taux_police"]), int(r["n"])]
                   for r in lire("agg_carte_grille.csv")]

    # ----- DS 7.2 : modèles
    comp = lire("ensemble_comparaison_modeles.csv")
    d["modeles"] = [{"nom": r["Modèle"], "auc": float(r["AUC test"]), "auc_train": float(r["AUC train"]),
                     "ecart": float(r["Écart train-test"]), "f1": float(r["F1"]), "bacc": float(r["Balanced acc."]),
                     "temps": round(float(r["Temps (s)"]))} for r in comp]
    for m in d["modeles"]:
        for k in ("auc", "auc_train", "ecart", "f1", "bacc"):
            m[k + "_fr"] = _fr(m[k], 3)
    d["modeles_graph"] = {"labels": [m["nom"] for m in d["modeles"]],
                          "auc": [m["auc"] for m in d["modeles"]],
                          "auc_train": [m["auc_train"] for m in d["modeles"]]}

    imp = {}
    for r in lire("importance_variables.csv"):
        v = r["variable"]
        base = next((k for k in sorted(VARIABLES, key=len, reverse=True) if v == k or v.startswith(k + "_")), v)
        nom = VARIABLES.get(base, base)
        imp[nom] = imp.get(nom, 0) + float(r["importance_gain"])
    imp = sorted(imp.items(), key=lambda t: t[1], reverse=True)
    mx = imp[0][1] if imp else 1
    d["importance"] = [{"libelle": k, "valeur": _fr(100 * v), "w": round(100 * v / mx, 1)} for k, v in imp]
    return d


# ----- simulateur
CHOIX = {
    "police_force": sorted(((str(k), v) for k, v in FORCES.items() if k != 48), key=lambda t: t[1]),
    "area": [("Urbain", "Ville"), ("Rural", "Campagne")],
    "speed_limit": [(str(v), f"{v} mph") for v in (20, 30, 40, 50, 60, 70)],
    "light": [("Jour", "Jour"), ("Nuit éclairée", "Nuit éclairée"), ("Nuit sans éclairage", "Nuit sans éclairage")],
    "weather": [("Beau temps", "Beau temps"), ("Pluie", "Pluie"), ("Pluie + vent fort", "Pluie et vent fort"),
                ("Brouillard", "Brouillard"), ("Neige", "Neige")],
    "road_surface": [("Sec", "Sèche"), ("Mouillé", "Mouillée"), ("Gel / verglas", "Verglas"), ("Neige", "Neige")],
    "road_type_cat": list(ROUTES.items()),
    "junction_detail_cat": list(JONCTIONS.items()),
    "first_road_class_cat": [(k, v) for k, v in CLASSES.items() if k != "2"],
    "day_of_week": [(str(k), JOURS[k]) for k in (2, 3, 4, 5, 6, 7, 1)],
    "season": [("Hiver", "Hiver"), ("Printemps", "Printemps"), ("Été", "Été"), ("Automne", "Automne")],
}
DEFAUTS = {"police_force": "1", "area": "Urbain", "speed_limit": "30", "light": "Jour", "weather": "Beau temps",
           "road_surface": "Sec", "road_type_cat": "6", "junction_detail_cat": "13", "first_road_class_cat": "3",
           "day_of_week": "4", "season": "Automne", "hour": "14", "vehicles": "2", "casualties": "1"}


def _valide(nom, v):
    if nom in CHOIX:
        return v if v in dict(CHOIX[nom]) else DEFAUTS[nom]
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        return int(DEFAUTS[nom])
    bornes = {"hour": (0, 23), "vehicles": (1, 9), "casualties": (1, 9)}[nom]
    return max(bornes[0], min(bornes[1], n))


def simuler(params):
    p = {k: _valide(k, params.get(k, DEFAUTS[k])) for k in DEFAUTS}
    f = next((x for x in donnees()["forces"] if str(x["code"]) == p["police_force"]), None)
    h, veh, vic = p["hour"], p["vehicles"], p["casualties"]
    entree = {
        "latitude": f["lat"] if f else None, "longitude": f["lon"] if f else None,
        "speed_limit": float(p["speed_limit"]), "log_vehicles": math.log1p(veh), "log_casualties": math.log1p(vic),
        "casualties_per_vehicle": vic / veh, "hour_sin": math.sin(2 * math.pi * h / 24),
        "hour_cos": math.cos(2 * math.pi * h / 24), "is_weekend": 1.0 if p["day_of_week"] in ("1", "7") else 0.0,
        "season": p["season"], "weather": p["weather"], "light": p["light"], "road_surface": p["road_surface"],
        "area": p["area"], "road_type_cat": p["road_type_cat"], "junction_detail_cat": p["junction_detail_cat"],
        "first_road_class_cat": p["first_road_class_cat"], "police_force": int(p["police_force"]),
    }
    brute, recal = predicteur.probabilite(entree)
    return {"proba": round(100 * recal, 1), "brute": round(100 * brute, 1),
            "decision": brute >= 0.5, "force": f["nom"] if f else "", "taux_force": f["taux"] if f else None}
