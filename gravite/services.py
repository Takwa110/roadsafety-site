"""Axe 1 (Mariem) : gravité dès la déclaration (DS 1.1) et prévision mensuelle (DS 1.2)."""
import csv
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
GRAVITES = [("Mortel", "Mortels"), ("Grave", "Graves"), ("Leger", "Légers")]
MODELES_PREV = {"Naif saisonnier": "Naïf saisonnier", "Moyenne saisonniere": "Moyenne saisonnière",
                "Ridge": "Ridge", "Random Forest": "Random Forest", "Gradient Boosting": "Gradient Boosting"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def lire(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return []
    with open(chemin, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def _mois(iso):
    a, m = iso[:4], int(iso[5:7])
    return f"{MOIS[m - 1]} {a}"


@lru_cache(maxsize=1)
def donnees():
    d = {}

    # ---------- DS 1.1 : classification de la gravité
    comp = lire("02_classif_comparaison_modeles.csv")
    d["modeles"] = [{
        "nom": r["modele"], "acc": float(r["Accuracy"]), "bacc": float(r["Balanced accuracy"]),
        "f1": float(r["Macro-F1"]), "r_mortel": float(r["Recall Mortel"]), "r_grave": float(r["Recall Grave"]),
    } for r in comp]
    for m in d["modeles"]:
        for k in ("acc", "bacc", "f1", "r_mortel", "r_grave"):
            m[k + "_pct"] = _fr(100 * m[k], 0)
    d["graph_modeles"] = {"labels": [m["nom"] for m in d["modeles"]],
                          "series": [{"nom": "Accuracy", "v": [m["acc"] for m in d["modeles"]]},
                                     {"nom": "Mortels repérés", "v": [m["r_mortel"] for m in d["modeles"]]},
                                     {"nom": "Graves repérés", "v": [m["r_grave"] for m in d["modeles"]]},
                                     {"nom": "Balanced accuracy", "v": [m["bacc"] for m in d["modeles"]]}]}

    conf = {}
    for r in lire("confusions.csv"):
        conf.setdefault(r["modele"], []).append(r)
    d["confusions"] = []
    for nom, lignes in conf.items():
        mat = []
        for r in lignes:
            vals = [int(r["Mortel"]), int(r["Grave"]), int(r["Léger"])]
            tot = sum(vals) or 1
            mat.append({"reel": r["reel"], "cellules": [
                {"n": _fr(v, 0), "pct": round(100 * v / tot), "diag": i == len(mat)} for i, v in enumerate(vals)]})
        alertes = sum(int(r["Mortel"]) for r in lignes)
        vrais = int(lignes[0]["Mortel"])
        d["confusions"].append({"nom": nom, "id": nom.split()[0].lower(), "lignes": mat,
                                "alertes": _fr(alertes, 0), "vrais": _fr(vrais, 0),
                                "ratio": round(alertes / vrais) if vrais else None})

    # ---------- DS 1.2 : séries mensuelles + prévisions
    hist = lire("05_prevision_donnees_mensuelles.csv")
    prev = lire("09_prevision_12_mois.csv")
    test = lire("08_prevision_validation_test.csv")
    comp = lire("07_prevision_comparaison_modeles.csv")
    choisis = {r["gravite"]: r["modele"] for r in comp if r["choisi"] == "True" and r["periode"] == "test"}

    series = {}
    for g, lib in GRAVITES:
        h = [(r["mois"], int(r[g])) for r in hist]
        p = [r for r in prev if r["gravite"] == g]
        t = [r for r in test if r["gravite"] == g and r["periode"] == "test" and r["modele"] == choisis.get(g)]
        n_h, n_p = len(h), len(p)
        labels = [_mois(m) for m, _ in h] + [_mois(r["mois"]) for r in p]
        tot_2025 = sum(v for m, v in h if m.startswith("2025"))
        tot_2026 = sum(float(r["prevision"]) for r in p)
        series[g] = {
            "libelle": lib, "modele": MODELES_PREV.get(choisis.get(g, ""), choisis.get(g, "")),
            "labels": labels,
            "reel": [v for _, v in h] + [None] * n_p,
            "test": [None] * (n_h - len(t)) + [float(r["prediction"]) for r in t] + [None] * n_p,
            "prev": [None] * (n_h - 1) + [h[-1][1]] + [float(r["prevision"]) for r in p],
            "bas": [None] * n_h + [float(r["borne_basse"]) for r in p],
            "haut": [None] * n_h + [float(r["borne_haute"]) for r in p],
            "tot_2025": _fr(tot_2025, 0), "tot_2026": _fr(tot_2026, 0),
            "evol": _fr(100 * (tot_2026 - tot_2025) / tot_2025, 1) if tot_2025 else "0",
            "hausse": tot_2026 >= tot_2025,
            "pic": _mois(max(p, key=lambda r: float(r["prevision"]))["mois"]) if p else "",
        }
    d["series"] = series

    tableau = []
    for g, lib in GRAVITES:
        for periode in ("validation", "test"):
            lignes = [r for r in comp if r["gravite"] == g and r["periode"] == periode]
            if not lignes:
                continue
            meilleur = min(float(r["MAE"]) for r in lignes)
            tableau.append({"gravite": lib, "periode": periode, "g": g, "modeles": [{
                "nom": MODELES_PREV.get(r["modele"], r["modele"]), "mae": _fr(float(r["MAE"])),
                "rmse": _fr(float(r["RMSE"])), "mape": _fr(float(r["MAPE_%"])),
                "choisi": r["choisi"] == "True", "meilleur": float(r["MAE"]) == meilleur} for r in lignes]})
    d["tableau_prev"] = tableau
    d["noms_methodes"] = list(MODELES_PREV.values())

    # gain du modèle retenu sur la référence naïve (test)
    gains = []
    for g, lib in GRAVITES:
        ch = next((r for r in comp if r["gravite"] == g and r["periode"] == "test" and r["choisi"] == "True"), None)
        nf = next((r for r in comp if r["gravite"] == g and r["periode"] == "test"
                   and r["modele"] == "Naif saisonnier"), None)
        if ch and nf:
            gains.append({"gravite": lib, "modele": MODELES_PREV[ch["modele"]], "mape": _fr(float(ch["MAPE_%"])),
                          "gain": _fr(100 * (1 - float(ch["MAE"]) / float(nf["MAE"])), 0)})
    d["gains"] = gains

    d["pipeline"] = lire("pipeline.csv")
    return d
