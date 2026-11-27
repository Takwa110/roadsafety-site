"""Axe 2 (Islem Korbi) : conditions routières les plus accidentogènes.

DS 2.2 : chi² et V de Cramér sur météo x éclairage x chaussée (+ heatmap).
DS 2.1 : XGBoost qui donne le niveau de risque (Faible / Moyen / Élevé) d'un tronçon.
Tout est lu dans conditions/data (fichiers d'Islem), en Python pur.
"""
import csv
import json
from functools import lru_cache
from pathlib import Path

from hotspots.services import ville_proche

from . import predicteur as P

DATA_DIR = Path(__file__).resolve().parent / "data"

LIB = {
    "road_type": {"Single_carriageway": "Chaussée unique", "Dual_carriageway": "Chaussées séparées",
                  "Roundabout": "Rond-point", "One_way": "Sens unique", "Slip_road": "Bretelle"},
    "junction_detail": {"No_junction": "Hors intersection", "T_junction": "Intersection en T",
                        "Crossroads": "Carrefour", "Multi_arm": "Carrefour à plus de 4 branches",
                        "Private_drive": "Sortie de propriété privée", "Other": "Autre intersection"},
    "carriageway_hazards": {"None": "Aucun", "Object": "Objet sur la chaussée", "Oil_mud": "Huile ou boue",
                            "Animal": "Animal", "Pedestrian": "Piéton sur la chaussée",
                            "Previous_collision": "Accident précédent", "Roadworks": "Travaux",
                            "Signal_issue": "Feux en panne", "Signs_issue": "Panneaux défaillants",
                            "Surface_defect": "Chaussée dégradée"},
    "weather_conditions": {"Fine": "Beau temps", "Rain": "Pluie", "Snow": "Neige", "Fog": "Brouillard",
                           "Other": "Autre"},
    "light_conditions": {"Daylight": "Jour", "Dark_lit": "Nuit éclairée", "Dark_unlit": "Nuit sans éclairage"},
    "road_surface_conditions": {"Dry": "Sèche", "Wet": "Mouillée", "Snow_ice": "Neige ou verglas",
                                "Flood": "Inondée"},
    "urban_or_rural_area": {"Urban": "Ville", "Rural": "Campagne"},
}
NOMS = {"speed_limit": "Limitation de vitesse", "road_type": "Type de route", "junction_detail": "Intersection",
        "carriageway_hazards": "Danger sur la chaussée", "weather_conditions": "Météo",
        "light_conditions": "Éclairage", "road_surface_conditions": "État de la chaussée",
        "urban_or_rural_area": "Ville ou campagne"}
ACP_NOMS = {"speed_limit": "Limitation de vitesse", "rural": "Campagne", "weather_risk": "Météo défavorable",
            "surface_risk": "Chaussée dégradée", "dark_and_bad_surface": "Nuit noire et chaussée dégradée",
            "darkness_level": "Obscurité", "high_winds": "Vent fort", "at_junction": "Intersection",
            "dual_carriageway": "Chaussées séparées", "log_casualties": "Nombre de victimes",
            "log_vehicles": "Nombre de véhicules", "hazard_on_road": "Obstacle sur la voie",
            "infra_defect": "Infrastructure défaillante"}
ORDRE_METEO = ["Fine", "Rain", "Snow", "Fog", "Other"]
ORDRE_LUMIERE = ["Daylight", "Dark_lit", "Dark_unlit"]
ORDRE_SURFACE = ["Dry", "Wet", "Snow_ice", "Flood"]
VITESSES = [20, 30, 40, 50, 60, 70]
DEFAUTS = {"speed_limit": 60, "road_type": "Single_carriageway", "junction_detail": "No_junction",
           "carriageway_hazards": "None", "weather_conditions": "Rain", "light_conditions": "Dark_unlit",
           "road_surface_conditions": "Wet", "urban_or_rural_area": "Rural"}
SCENARIOS = [
    ("Campagne, nuit et pluie", DEFAUTS),
    ("Centre-ville, beau temps", {"speed_limit": 30, "road_type": "Single_carriageway",
                                  "junction_detail": "T_junction", "carriageway_hazards": "None",
                                  "weather_conditions": "Fine", "light_conditions": "Daylight",
                                  "road_surface_conditions": "Dry", "urban_or_rural_area": "Urban"}),
    ("Rond-point verglacé", {"speed_limit": 40, "road_type": "Roundabout", "junction_detail": "Other",
                             "carriageway_hazards": "None", "weather_conditions": "Snow",
                             "light_conditions": "Dark_lit", "road_surface_conditions": "Snow_ice",
                             "urban_or_rural_area": "Urban"}),
    ("Voie rapide à 70 mph", {"speed_limit": 70, "road_type": "Dual_carriageway",
                              "junction_detail": "No_junction", "carriageway_hazards": "None",
                              "weather_conditions": "Fine", "light_conditions": "Daylight",
                              "road_surface_conditions": "Dry", "urban_or_rural_area": "Rural"}),
]
NIVEAUX = {"Faible": ("faible", "Faible"), "Moyen": ("moyen", "Moyen"), "Eleve": ("eleve", "Élevé")}


def lib(var, code):
    return LIB.get(var, {}).get(code, code)


def _fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def lire(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return []
    with open(chemin, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lire_json(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return {}
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _puissance(p):
    """1.3e-40 -> « 1,3 × 10⁻⁴⁰ » ; 0 (sous la précision machine) -> « < 10⁻³⁰⁰ »."""
    if p == 0:
        return "< 10⁻³⁰⁰"
    m, e = f"{p:.1e}".split("e")
    return f"{m.replace('.', ',')} × 10{str(int(e)).translate(SUP)}"


def _teinte(taux, bas=15, haut=45):
    """Taux KSI (%) -> intensité 0-100 pour la heatmap."""
    return max(0, min(100, round((taux - bas) / (haut - bas) * 100)))


@lru_cache(maxsize=1)
def donnees():
    d = {}
    met = lire_json("axe2_metriques.json")
    d["met"] = met
    d["n_total"] = _fr(met.get("n_collisions", 513801), 0)
    d["ksi_global"] = _fr(met.get("ksi_global_pct", 24.2))

    # ----- DS 2.2 : heatmap météo x éclairage x chaussée
    cellules = {(r["weather_conditions"], r["light_conditions"], r["road_surface_conditions"]):
                (int(r["n_collisions"]), float(r["ksi_rate"]) * 100) for r in lire("axe2_heatmap_conditions.csv")}
    lignes = []
    for lu in ORDRE_LUMIERE:
        for su in ORDRE_SURFACE:
            cases = []
            for me in ORDRE_METEO:
                c = cellules.get((me, lu, su))
                if c:
                    cases.append({"taux": _fr(c[1], 0), "n": _fr(c[0], 0), "p": _teinte(c[1]),
                                  "fonce": c[1] >= 31, "titre": f"{lib('weather_conditions', me)}, "
                                  f"{lib('light_conditions', lu).lower()}, chaussée {lib('road_surface_conditions', su).lower()}"})
                else:
                    cases.append(None)
            lignes.append({"lumiere": lib("light_conditions", lu), "surface": lib("road_surface_conditions", su),
                           "premier": su == ORDRE_SURFACE[0], "cases": cases})
    d["heatmap"] = {"colonnes": [lib("weather_conditions", m) for m in ORDRE_METEO], "lignes": lignes}
    pires = sorted(((k, v) for k, v in cellules.items() if v[0] >= 300), key=lambda kv: -kv[1][1])
    d["pire_combo"] = {"texte": f"{lib('light_conditions', pires[0][0][1]).lower()}, "
                                f"chaussée {lib('road_surface_conditions', pires[0][0][2]).lower()}",
                       "taux": _fr(pires[0][1][1], 0)} if pires else None
    ref = cellules.get(("Fine", "Daylight", "Dry"))
    d["reference"] = {"taux": _fr(ref[1], 0), "n": _fr(ref[0], 0)} if ref else None

    tests = []
    for r in lire("axe2_ds22_tests.csv"):
        noms = [NOMS[v] for v in r["combinaison"].split(" x ")]
        v = float(r["cramers_v"])
        p = float(r["p_value"])
        tests.append({"nom": " × ".join(noms), "niveau": len(noms), "modalites": r["modalites"],
                      "chi2": _fr(float(r["chi2"]), 1), "ddl": r["ddl"], "v": _fr(v, 3), "w": round(v / 0.08 * 100, 1),
                      "p": _puissance(p),
                      "sig": r["significatif"] == "True"})
    d["tests"] = tests
    d["n_sig"] = sum(t["sig"] for t in tests)

    # ----- tronçons-types (route x intersection x vitesse)
    seg = [{"route": r["road_type"], "jonction": r["junction_detail"], "vitesse": int(r["speed_limit"]),
            "n": int(r["n_collisions"]), "taux": float(r["ksi_rate"]) * 100} for r in lire("axe2_segments.csv")]
    def _ligne(s):
        j = lib("junction_detail", s["jonction"])
        return {"libelle": f"{lib('road_type', s['route'])}, {j[0].lower() + j[1:]}",
                "vitesse": s["vitesse"], "n_fr": _fr(s["n"], 0), "taux_fr": _fr(s["taux"], 0),
                "w": round(s["taux"] / 45 * 100, 1)}
    fiables = [s for s in seg if s["n"] >= 300]
    d["segments_haut"] = [_ligne(s) for s in sorted(fiables, key=lambda s: -s["taux"])[:8]]
    d["segments_bas"] = [_ligne(s) for s in sorted(fiables, key=lambda s: s["taux"])[:5]]
    courbes = {}
    for s in seg:
        c = courbes.setdefault(s["route"], {})
        n, k = c.get(s["vitesse"], (0, 0.0))
        c[s["vitesse"]] = (n + s["n"], k + s["n"] * s["taux"])
    d["vitesse_graph"] = {"labels": [f"{v} mph" for v in VITESSES], "series": [
        {"nom": lib("road_type", r), "valeurs": [round(courbes[r][v][1] / courbes[r][v][0], 1)
                                               if v in courbes[r] and courbes[r][v][0] >= 300 else None
                                               for v in VITESSES]}
        for r in ["Single_carriageway", "Dual_carriageway", "Roundabout", "One_way", "Slip_road"] if r in courbes]}

    # ----- carte 0,1°
    grille = [[float(r["lat"]), float(r["lon"]), int(r["n_collisions"]), round(float(r["ksi_rate"]) * 100, 1)]
              for r in lire("axe2_map.csv")]
    d["grille"] = grille
    d["n_mailles"] = _fr(len(grille), 0)
    gros = [g for g in grille if g[2] >= 300]
    d["mailles_haut"] = [{"lieu": ville_proche(g[0], g[1]), "taux": _fr(g[3], 0), "n": _fr(g[2], 0),
                          "lat": g[0], "lon": g[1]} for g in sorted(gros, key=lambda g: -g[3])[:6]]
    d["mailles_bas"] = [{"lieu": ville_proche(g[0], g[1]), "taux": _fr(g[3], 0), "n": _fr(g[2], 0),
                         "lat": g[0], "lon": g[1]} for g in sorted(gros, key=lambda g: g[3])[:6]]
    londres = [g for g in grille if 51.3 <= g[0] <= 51.7 and -0.5 <= g[1] <= 0.3]
    nl = sum(g[2] for g in londres)
    d["londres"] = _fr(sum(g[2] * g[3] for g in londres) / nl, 0) if nl else None

    # ----- DS 2.1 : modèle
    imp = lire("axe2_importance.csv")
    groupes = {}
    for r in imp:
        var = next((v for v in P.VARIABLES if r["variable"].startswith(v + "_")), r["variable"])
        groupes[var] = groupes.get(var, 0) + float(r["gain_%"])
    mx = max(groupes.values()) if groupes else 1
    d["importance"] = [{"libelle": NOMS.get(v, v), "valeur": _fr(g, 1), "w": round(g / mx * 100, 1)}
                       for v, g in sorted(groupes.items(), key=lambda kv: -kv[1])]
    top = imp[:8]
    mx2 = float(top[0]["gain_%"]) if top else 1
    d["importance_fine"] = []
    for r in top:
        var = next((v for v in P.VARIABLES if r["variable"].startswith(v + "_")), None)
        libelle = NOMS["speed_limit"] if var is None else \
            f"{NOMS[var]} : {lib(var, r['variable'][len(var) + 1:]).lower()}"
        d["importance_fine"].append({"libelle": libelle, "valeur": _fr(float(r["gain_%"]), 1),
                                     "w": round(float(r["gain_%"]) / mx2 * 100, 1)})
    d["niveaux"] = [{"cle": NIVEAUX[n][0], "nom": NIVEAUX[n][1], "n": _fr(k, 0), "taux": _fr(t * 100, 1),
                     "w": round(t * 100 / 35 * 100, 1)} for n, k, t in met.get("niveaux", [])]
    d["n_test"] = _fr(met.get("n_test", 102761), 0)
    d["auc"] = _fr(met.get("auc_test", 0.584), 3)
    d["auc_train"] = _fr(met.get("auc_train", 0.594), 3)
    d["rappel"] = _fr(met.get("rappel_ksi", 0.456) * 100, 0)
    d["seuils"] = {"moyen": _fr(P.SEUIL_MOYEN, 4), "eleve": _fr(P.SEUIL_ELEVE, 4)}

    acp = lire_json("axe2_acp.json")
    if acp:
        d["acp"] = {"labels": [f"PC{i + 1}" for i in range(len(acp["valeurs_propres"]))],
                    "vp": acp["valeurs_propres"], "cumul": [], "kaiser": acp["axes_kaiser"], "a80": acp["axes_80"],
                    "plan": _fr(acp["variance_pct"][0] + acp["variance_pct"][1], 1),
                    "pc1": _fr(acp["variance_pct"][0], 1), "pc2": _fr(acp["variance_pct"][1], 1),
                    "cercle": [{"nom": ACP_NOMS.get(n, n), "x": x, "y": y} for n, x, y in acp["cercle"]]}
        s = 0
        for v in acp["variance_pct"]:
            s += v
            d["acp"]["cumul"].append(round(s, 2))
    return d


def choix():
    m = P.modalites()
    champs = [{"nom": "speed_limit", "libelle": NOMS["speed_limit"],
               "options": [(str(v), f"{v} mph") for v in VITESSES]}]
    for v in P.VARIABLES:
        champs.append({"nom": v, "libelle": NOMS[v], "options": [(c, lib(v, c)) for c in m[v]]})
    for c in champs:
        c["defaut"] = str(DEFAUTS[c["nom"]])
    return champs


def _lire_entree(data):
    m = P.modalites()
    e = {}
    try:
        e["speed_limit"] = int(data.get("speed_limit", DEFAUTS["speed_limit"]))
    except (TypeError, ValueError):
        e["speed_limit"] = DEFAUTS["speed_limit"]
    if e["speed_limit"] not in VITESSES:
        e["speed_limit"] = DEFAUTS["speed_limit"]
    for v in P.VARIABLES:
        val = data.get(v, DEFAUTS[v])
        e[v] = val if val in m[v] else DEFAUTS[v]
    return e


def simuler(data):
    e = _lire_entree(data)
    p, p_cal, niv = P.predire(e)
    taux_obs = {n: t for n, _, t in donnees()["met"].get("niveaux", [])}

    # Leviers actionnables par un gestionnaire de voirie
    essais = []
    for v in VITESSES:
        if v < e["speed_limit"]:
            essais.append((f"Limiter à {v} mph", {"speed_limit": v}))
    if e["light_conditions"] == "Dark_unlit":
        essais.append(("Éclairer la route", {"light_conditions": "Dark_lit"}))
    if e["carriageway_hazards"] != "None":
        essais.append(("Dégager la chaussée", {"carriageway_hazards": "None"}))
    if e["road_surface_conditions"] == "Snow_ice":
        essais.append(("Saler la chaussée", {"road_surface_conditions": "Wet"}))
    leviers = []
    meilleur_vitesse = None
    for nom, modif in essais:
        q, q_cal, _ = P.predire({**e, **modif})
        if "speed_limit" in modif:
            if meilleur_vitesse is None or q < meilleur_vitesse[1]:
                meilleur_vitesse = (nom, q, q_cal)
            continue
        leviers.append((nom, q, q_cal))
    if meilleur_vitesse:
        leviers.append(meilleur_vitesse)
    leviers = [{"nom": n, "cal_fr": _fr(c * 100, 0), "niveau": NIVEAUX[P.niveau(q)][1],
                "cle": NIVEAUX[P.niveau(q)][0]}
               for n, q, c in sorted(leviers, key=lambda l: l[1]) if (p_cal - c) * 100 >= 0.5]

    return {"proba": round(p, 4), "proba_fr": _fr(p, 3), "cal": round(p_cal * 100, 1), "cal_fr": _fr(p_cal * 100, 0),
            "niveau": NIVEAUX[niv][1], "cle": NIVEAUX[niv][0],
            "taux_obs": _fr(taux_obs.get(niv, 0) * 100, 0), "leviers": leviers[:3]}
