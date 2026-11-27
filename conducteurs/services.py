"""Axe 4 (Yasmine) : conducteurs impliqués dans des dérapages et sorties de route."""
import csv
import json
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

MANOEUVRES = {1: "Marche arrière", 2: "Stationné", 3: "À l'arrêt, attend d'avancer", 4: "Ralentit ou s'arrête",
              5: "Démarre", 6: "Demi-tour", 7: "Tourne à gauche", 8: "Attend de tourner à gauche",
              9: "Tourne à droite", 10: "Attend de tourner à droite", 11: "Change de voie vers la gauche",
              12: "Change de voie vers la droite", 13: "Dépasse un véhicule en mouvement",
              14: "Dépasse un véhicule arrêté", 15: "Dépasse par la gauche (côté trottoir)",
              16: "Prend un virage à gauche", 17: "Prend un virage à droite", 18: "Va tout droit (ancien code)",
              19: "Va tout droit", 20: "Se gare"}
VEHICULES = {9: "Voiture", 109: "Voiture", 11: "Bus ou car", 19: "Utilitaire"}
PROPULSION = {1: "Essence", 2: "Diesel", 3: "Électrique", 8: "Hybride"}
TRAJETS = {1: "Trajet professionnel", 2: "Domicile-travail", 9: "Loisir"}
VARIABLES = {"vehicle_manoeuvre": "Manœuvre", "sex_of_driver": "Sexe du conducteur", "vehicle_type": "Type de véhicule",
             "first_point_of_impact": "Point d'impact", "age_of_driver": "Âge du conducteur",
             "junction_location": "Position dans l'intersection", "propulsion_code": "Carburant",
             "towing_and_articulation": "Remorque", "journey_purpose_of_driver": "Motif du trajet",
             "engine_capacity_cc": "Cylindrée", "vehicle_direction_from": "Direction d'arrivée",
             "vehicle_location_restricted_lane": "Voie réservée", "PC1": "Composante ACP 1",
             "PC2": "Composante ACP 2", "PC3": "Composante ACP 3", "PC4": "Composante ACP 4"}


def lire(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return []
    with open(chemin, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def _i(v):
    return int(float(v))


def _nom_profil(p):
    age, age_v, cc = float(p["age_conducteur"]), float(p["age_vehicule"]), float(p["cylindree_moy"])
    if cc > 5000:
        return "Poids lourds et cars"
    if age_v > 10:
        return "Véhicules anciens"
    if age >= 50:
        return "Conducteurs seniors"
    if age < 30:
        return "Jeunes conducteurs"
    return f"Profil {p['profil']}"


def _taux(rows, cle, libelle, n_min=1000):
    lignes = []
    for r in rows:
        if _i(r["n"]) < n_min:
            continue
        lignes.append({"code": r[cle], "libelle": libelle(r[cle]), "n": _i(r["n"]),
                       "derapage": 100 * float(r["derapage"]), "sortie": 100 * float(r["sortie"])})
    if not lignes:
        return []
    mx_d = max(l["derapage"] for l in lignes) or 1
    mx_s = max(l["sortie"] for l in lignes) or 1
    for l in lignes:
        l.update(w_d=round(100 * l["derapage"] / mx_d, 1), w_s=round(100 * l["sortie"] / mx_s, 1),
                 d_fr=_fr(l["derapage"]), s_fr=_fr(l["sortie"]), n_fr=_fr(l["n"], 0))
    return lignes


@lru_cache(maxsize=1)
def donnees():
    d = {}

    # ---------- DS 4.2 : profils
    taux_profils = {r["profil"]: r for r in lire("profils_conducteurs.csv")}
    profils = []
    for p in lire("profils_base.csv"):
        t = taux_profils.get(p["profil"])
        profils.append({
            "id": _i(p["profil"]) + 1, "nom": _nom_profil(p), "part": _fr(float(p["part_pct"])),
            "n": _fr(_i(p["n"]), 0), "age": round(float(p["age_conducteur"])),
            "age_vehicule": _fr(float(p["age_vehicule"])), "cc": _fr(float(p["cylindree_moy"]), 0),
            "hommes": round(float(p["hommes_pct"])),
            "vehicule": VEHICULES.get(_i(p["vehicule_dominant"]), "Autre"),
            "carburant": PROPULSION.get(_i(p["propulsion_dominante"]), "Autre"),
            "carburant_pct": round(float(p["propulsion_pct"])),
            "derapage": 100 * float(t["derapage"]) if t else None,
            "sortie": 100 * float(t["sortie"]) if t else None,
        })
    if profils and profils[0]["derapage"] is not None:
        mx_d = max(p["derapage"] for p in profils) or 1
        mx_s = max(p["sortie"] for p in profils) or 1
        for p in profils:
            p.update(w_d=round(100 * p["derapage"] / mx_d, 1), w_s=round(100 * p["sortie"] / mx_s, 1),
                     d_fr=_fr(p["derapage"]), s_fr=_fr(p["sortie"]))
        d["profil_cible"] = max(profils, key=lambda p: p["derapage"] + p["sortie"])
    d["profils"] = profils

    k = lire("choix_k.csv")
    d["choix_k"] = {"k": [_i(r["k"]) for r in k], "silhouette": [float(r["silhouette"]) for r in k],
                    "db": [float(r["davies_bouldin"]) for r in k]}
    d["clustering"] = [dict(c, bruit_pct=_fr(float(c["bruit_pct"])), silhouette=_fr(float(c["silhouette"]), 3),
                            methode=c["methode"].replace("0.", "0,"))
                       for c in lire("comparaison_clustering.csv")]
    acp = lire("acp_variance.csv")
    d["acp"] = {"labels": [r["axe"] for r in acp], "pct": [float(r["variance_pct"]) for r in acp]}

    # ---------- DS 4.1 : manoeuvres (export Colab optionnel)
    man = _taux(lire("manoeuvres.csv"), "vehicle_manoeuvre", lambda c: MANOEUVRES.get(_i(c), f"Code {_i(c)}"))
    man.sort(key=lambda l: l["derapage"], reverse=True)
    d["manoeuvres"] = man

    # ---------- conducteurs : âge x sexe
    ag = lire("age_sexe.csv")
    if ag:
        tranches = list(dict.fromkeys(r["tranche"] for r in ag))
        def serie(sexe, cle):
            m = {r["tranche"]: 100 * float(r[cle]) for r in ag if _i(r["sex_of_driver"]) == sexe}
            return [round(m.get(t, 0), 2) for t in tranches]
        d["age_sexe"] = {"tranches": tranches,
                         "derapage": {"hommes": serie(1, "derapage"), "femmes": serie(2, "derapage")},
                         "sortie": {"hommes": serie(1, "sortie"), "femmes": serie(2, "sortie")}}
        top = max(ag, key=lambda r: float(r["derapage"]) + float(r["sortie"]))
        d["age_cible"] = {"tranche": top["tranche"], "sexe": "hommes" if _i(top["sex_of_driver"]) == 1 else "femmes",
                          "d": _fr(100 * float(top["derapage"])), "s": _fr(100 * float(top["sortie"]))}

    veh = _taux(lire("vehicules.csv"), "famille", lambda c: c)
    veh.sort(key=lambda l: l["derapage"], reverse=True)
    d["vehicules"] = veh
    an = lire("annees.csv")
    if an:
        d["annees"] = {"labels": [str(_i(r["collision_year"])) for r in an],
                       "derapage": [round(100 * float(r["derapage"]), 2) for r in an],
                       "sortie": [round(100 * float(r["sortie"]), 2) for r in an]}

    # ---------- modèle XGBoost
    imp = lire("importance_xgb.csv")
    mx = max((float(r["importance"]) for r in imp), default=1)
    d["importance"] = [{"libelle": VARIABLES.get(r["variable"], r["variable"]),
                        "valeur": _fr(100 * float(r["importance"])), "w": round(100 * float(r["importance"]) / mx, 1)}
                       for r in imp]
    chemin = DATA_DIR / "metriques_xgb.json"
    if chemin.exists():
        m = json.loads(chemin.read_text(encoding="utf-8"))
        (tn, fp), (fn, tp) = m["confusion"]
        d["xgb"] = {"auc": _fr(m["auc"], 3), "pr_auc": _fr(m["pr_auc"], 3), "base": _fr(100 * m["taux_base"]),
                    "rappel": _fr(100 * tp / (tp + fn), 0), "precision": _fr(100 * tp / (tp + fp), 0),
                    "conf": [[_fr(tn, 0), _fr(fp, 0)], [_fr(fn, 0), _fr(tp, 0)]],
                    "conf_pct": [[round(100 * tn / (tn + fp)), round(100 * fp / (tn + fp))],
                                 [round(100 * fn / (fn + tp)), round(100 * tp / (fn + tp))]],
                    "deciles": [round(100 * x, 1) for x in m["lift_deciles"]],
                    "haut": _fr(100 * m["lift_deciles"][-1]), "bas": _fr(100 * m["lift_deciles"][0]),
                    "ratio": round(m["lift_deciles"][-1] / m["lift_deciles"][0]) if m["lift_deciles"][0] else None}
    roc = lire("roc.csv")
    d["roc"] = [[float(r["fpr"]), float(r["tpr"])] for r in roc]
    d["seuils"] = [{"seuil": _fr(float(r["seuil"])), "rappel": _fr(100 * float(r["rappel"]), 0),
                    "precision": _fr(100 * float(r["precision"]), 0), "alertes": _fr(float(r["alertes_pct"]), 0),
                    "retenu": float(r["seuil"]) == 0.5} for r in lire("seuils.csv")]
    return d
