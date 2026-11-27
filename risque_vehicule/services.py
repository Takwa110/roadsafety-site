"""Chargement du modèle XGBoost (Python pur) et des tables exportées depuis Colab."""
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

from .labels import LIBELLES_VARIABLES, libelle_modalite, libelle_colonne
from .xgb_pur import ModeleXGBPur

DATA_DIR = Path(__file__).resolve().parent / "data"
CLASSES = ["Faible", "Moyen", "Élevé"]


# ---------------------------------------------------------------- modèle

@lru_cache(maxsize=1)
def charger_meta():
    with open(DATA_DIR / "modele_meta.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def charger_modele():
    meta = charger_meta()
    return ModeleXGBPur(DATA_DIR / "modele_xgb.json", len(meta["classes"]),
                        meta.get("marge_base"))


def _tri_code(code):
    try:
        v = float(code)
        return (1, 0) if v < 0 else (0, v)
    except ValueError:
        return (0, code)


def modalites(variable):
    prefixe = variable + "_"
    codes = [c[len(prefixe):] for c in charger_meta()["columns"] if c.startswith(prefixe)]
    return sorted(codes, key=_tri_code)


def choix(variable):
    return [(code, libelle_modalite(variable, code)) for code in modalites(variable)]


def predire(entree):
    """Renvoie [{classe, proba, multiple}] ; multiple = proba / proba moyenne du test."""
    meta = charger_meta()
    x = dict.fromkeys(meta["columns"], 0.0)
    for c in meta["num"]:
        if c == "log_cc":
            x[c] = math.log1p(float(entree["engine_capacity_cc"]))
        else:
            x[c] = float(entree[c])
    for c in meta["cat"]:
        cle = f"{c}_{entree[c]}"
        if cle in x:
            x[cle] = 1.0
    probas = charger_modele().predict_proba([x[c] for c in meta["columns"]])
    moyennes = meta.get("proba_moyenne", {})
    res = []
    for classe, p in zip(meta["classes"], probas):
        moy = moyennes.get(classe)
        res.append({"classe": classe, "proba": p, "multiple": p / moy if moy else None})
    return res


def _multiple(resultats, classe="Élevé"):
    r = next((r for r in resultats if r["classe"] == classe), None)
    return r["multiple"] if r and r["multiple"] is not None else (r["proba"] if r else None)


# Leviers testés pour « ce qui ferait baisser le risque »
LEVIERS = [
    ("speed_limit", "30", {}, "Limitation à 30 mph"),
    ("light_conditions", "1", {}, "De jour"),
    ("urban_or_rural_area", "1", {}, "En agglomération"),
    ("weather_conditions", "1", {}, "Par beau temps"),
    ("road_surface_conditions", "1", {}, "Sur chaussée sèche"),
    ("vehicle_group", "Voiture", {"engine_capacity_cc": 1600}, "En voiture"),
    ("road_type", "3", {}, "Sur route à chaussées séparées"),
]


def leviers(entree, multiple_actuel):
    sorties = []
    for var, valeur, extra, libelle in LEVIERS:
        if str(entree.get(var)) == valeur or valeur not in modalites(var):
            continue
        alt = dict(entree, **extra)
        alt[var] = valeur
        m = _multiple(predire(alt))
        if m is not None and m < multiple_actuel * 0.95:
            sorties.append({"libelle": libelle, "multiple": round(m, 2),
                            "baisse": round(100 * (1 - m / multiple_actuel))})
    heure = int(entree.get("hour", 12))
    if heure < 7 or heure > 20:
        alt = dict(entree, hour=14)
        m = _multiple(predire(alt))
        if m is not None and m < multiple_actuel * 0.95:
            sorties.append({"libelle": "En journée (14 h)", "multiple": round(m, 2),
                            "baisse": round(100 * (1 - m / multiple_actuel))})
    return sorted(sorties, key=lambda s: s["multiple"])[:4]


def niveau(m):
    if m is None:
        return {"code": "inconnu", "libelle": "", "icone": ""}
    if m >= 1.5:
        return {"code": "eleve", "libelle": "Nettement au-dessus de la moyenne", "icone": "▲"}
    if m >= 0.8:
        return {"code": "moyen", "libelle": "Proche de la moyenne", "icone": "●"}
    return {"code": "faible", "libelle": "En dessous de la moyenne", "icone": "▼"}


def simuler(entree):
    """Résultat complet pour la page et l'API."""
    res = predire(entree)
    m = _multiple(res)
    noms = {"Faible": "Accident léger", "Moyen": "Accident grave", "Élevé": "Accident mortel"}
    return {
        "resultats": [{"classe": r["classe"], "libelle": noms.get(r["classe"], r["classe"]),
                       "multiple": round(r["multiple"], 2) if r["multiple"] is not None else None,
                       "proba": round(r["proba"], 4)} for r in res],
        "mortel": round(m, 2) if m is not None else None,
        "niveau": niveau(m),
        "leviers": leviers(entree, m) if m else [],
    }


# ---------------------------------------------------------------- données du tableau de bord

def lire_csv(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return None, []
    with open(chemin, encoding="utf-8") as f:
        lignes = [l for l in csv.reader(f) if l]
    return lignes[0], lignes[1:]


def _fr(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


def table_risque(fichier, variable=None, ordre=None, tri="mortel"):
    """CSV crosstab (index, Faible, Moyen, Élevé) -> lignes prêtes pour les barres HTML."""
    entete, rows = lire_csv(fichier)
    if not entete:
        return None
    idx = {n: i for i, n in enumerate(entete)}
    lignes = []
    for r in rows:
        code = r[0]
        try:
            code_norm = str(int(float(code)))
        except ValueError:
            code_norm = code
        if code_norm in ("-1",):
            continue
        lib = libelle_modalite(variable, code_norm) if variable else code
        lignes.append({"code": code_norm, "libelle": lib,
                       "grave": float(r[idx["Moyen"]]), "mortel": float(r[idx["Élevé"]])})
    if ordre == "code":
        lignes.sort(key=lambda l: _tri_code(l["code"]))
    elif ordre:
        lignes.sort(key=lambda l: ordre.index(l["libelle"]) if l["libelle"] in ordre else 99)
    else:
        lignes.sort(key=lambda l: l[tri], reverse=True)
    max_g = max((l["grave"] for l in lignes), default=1) or 1
    max_m = max((l["mortel"] for l in lignes), default=1) or 1
    for l in lignes:
        l["w_grave"] = round(100 * l["grave"] / max_g, 1)
        l["w_mortel"] = round(100 * l["mortel"] / max_m, 1)
        l["grave_fr"] = _fr(l["grave"])
        l["mortel_fr"] = _fr(l["mortel"], 2)
    return lignes


ICONES = {"Voiture": "🚗", "Moto": "🏍️", "Taxi": "🚕", "Utilitaire": "🚐", "Poids lourd": "🚚",
          "Bus/Car": "🚌", "Agricole": "🚜", "Autre": "🛻"}


def _ratio(lignes, haut, bas, cle="mortel"):
    a = next((l for l in lignes if l["libelle"] == haut or l["code"] == haut), None)
    b = next((l for l in lignes if l["libelle"] == bas or l["code"] == bas), None)
    if a and b and b[cle]:
        return _fr(a[cle] / b[cle])
    return None


def donnees_dashboard():
    d = {}

    # Véhicules
    veh = table_risque("risque_par_vehicule.csv")
    if veh:
        for l in veh:
            l["icone"] = ICONES.get(l["libelle"], "")
        d["vehicule"] = veh
        d["vehicule_insight"] = (veh[0]["libelle"], veh[0]["mortel_fr"],
                                 _ratio(veh, veh[0]["libelle"], "Voiture"))

    # Vitesse : panneaux ronds
    vit = table_risque("risque_par_vitesse.csv", variable="speed_limit", ordre="code")
    if vit:
        for l in vit:
            l["mph"] = l["code"]
        d["vitesse"] = vit
        d["vitesse_ratio"] = _fr(max(l["mortel"] for l in vit) / min(l["mortel"] for l in vit))
        pic = max(vit, key=lambda l: l["mortel"])
        d["vitesse_pic"] = pic["mph"]

    # Âge
    age = table_risque("risque_par_age.csv", ordre=["<25", "25-34", "35-49", "50-64", "65+"])
    if age:
        d["age"] = age
        d["age_ratio"] = _ratio(age, "65+", "35-49")

    # Profils (clustering)
    prof = table_risque("risque_par_profil.csv")
    if prof:
        d["profil"] = prof

    # Zone urbaine / rurale (export optionnel)
    zone = table_risque("risque_par_zone.csv", variable="urban_or_rural_area", ordre="code")
    if zone:
        zone = [z for z in zone if z["code"] in ("1", "2")]
        d["zone"] = zone
        d["zone_ratio"] = _ratio(zone, "2", "1")

    # Luminosité, météo (exports optionnels)
    lum = table_risque("risque_par_lumiere.csv", variable="light_conditions")
    if lum:
        d["lumiere"] = [l for l in lum if l["code"] not in ("7",)]
    met = table_risque("risque_par_meteo.csv", variable="weather_conditions")
    if met:
        d["meteo"] = [l for l in met if l["code"] not in ("8", "9")]

    # Heure (export optionnel) -> courbe
    heure = table_risque("risque_par_heure.csv", ordre="code")
    if heure:
        d["heure"] = {"labels": [f"{int(l['code'])} h" for l in heure],
                      "mortel": [round(l["mortel"], 2) for l in heure],
                      "grave": [round(l["grave"], 2) for l in heure]}
        pic = max(heure, key=lambda l: l["mortel"])
        creux = min(heure, key=lambda l: l["mortel"])
        d["heure_insight"] = (pic["code"], _fr(pic["mortel"], 2), creux["code"],
                              _fr(creux["mortel"], 2))

    # Importance des variables
    _, rows = lire_csv("importance_variables.csv")
    if rows:
        rows = sorted(rows, key=lambda r: float(r[1]), reverse=True)
        mx = float(rows[0][1])
        d["importance"] = [{"libelle": LIBELLES_VARIABLES.get(r[0], r[0]),
                            "valeur": _fr(float(r[1])), "w": round(100 * float(r[1]) / mx, 1)}
                           for r in rows]

    # Comparaison des modèles
    entete, rows = lire_csv("comparaison_modeles.csv")
    if entete:
        idx = {n: i for i, n in enumerate(entete)}
        metriques = [m for m in ["F1 macro", "Recall Élevé", "AUC macro"] if m in idx]
        d["comparaison"] = {
            "labels": [r[idx["Modèle"]] for r in rows],
            "series": [{"nom": "Rappel (mortel)" if m == "Recall Élevé" else m, "valeurs": [float(r[idx[m]]) for r in rows]} for m in metriques],
        }
        noms = {"Recall Élevé": "Rappel (mortel)", "F1 macro": "F1 macro", "AUC macro": "AUC macro"}
        lignes = []
        for r in rows:
            lignes.append([v if i == idx["Modèle"] else _fr(float(v), 3) for i, v in enumerate(r)])
        d["comparaison_table"] = {"entete": [noms.get(h, h) for h in entete], "lignes": lignes}

    # Matrice de confusion (XGBoost)
    entete, rows = lire_csv("matrice_confusion.csv")
    if entete:
        mat = []
        for r in rows:
            vals = [int(v) for v in r[1:]]
            tot = sum(vals) or 1
            mat.append({"reel": r[0], "cellules": [
                {"n": f"{v:,}".replace(",", " "), "pct": round(100 * v / tot),
                 "diag": i == len(mat)} for i, v in enumerate(vals)]})
        d["confusion"] = {"predits": entete[1:], "lignes": mat}

    # ACP : éboulis + cercle de corrélation (exports optionnels)
    entete, rows = lire_csv("acp_variance.csv")
    if entete:
        rows = rows[:12]
        d["acp_variance"] = {"labels": [f"Axe {int(float(r[0]))}" for r in rows],
                             "pct": [float(r[2]) for r in rows],
                             "cumul": [float(r[3]) for r in rows]}
    entete, rows = lire_csv("acp_cercle.csv")
    if entete:
        fleches = []
        for r in rows:
            x, y = float(r[1]), float(r[2])
            if math.hypot(x, y) < 0.3:
                continue
            fleches.append({"libelle": libelle_colonne(r[0]),
                            "x2": round(200 + 170 * x, 1), "y2": round(200 - 170 * y, 1),
                            "tx": round(200 + 186 * x, 1), "ty": round(200 - 186 * y, 1),
                            "ancre": "start" if x >= 0 else "end"})
        d["acp_cercle"] = fleches
    return d
