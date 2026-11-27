"""
axe3_predict.py — Axe 3 (usagers vulnérables & comportement piéton)
Prédiction en Python pur : aucune dépendance (pas de numpy, pandas, sklearn ni xgboost).

Fichiers lus (dossier export_django_axe3/) :
  - axe3_ds31_modele_xgb.json      modèle XGBoost DS3.1 (save_model)
  - axe3_ds31_modele_meta.json     prétraitement, seuil, nombre d'arbres à utiliser
  - axe3_ds32_clustering_meta.json prétraitement, ACP et centres K-Means DS3.2

Utilisation (ex. dans une vue Django) :
    from axe3_predict import Axe3
    axe3 = Axe3("chemin/vers/export_django_axe3")
    axe3.predire_pieton({"age_of_casualty": 72, "sex_of_casualty": 2, "hour": 18, ...})
    axe3.profil_pieton({"age_of_casualty": 72, ..., "pedestrian_location": 5, "pedestrian_movement": 1})

Les entrées sont les codes STATS19 bruts (voir LISEZMOI_axe3.md). Une valeur absente
ou « inconnue » est remplacée comme au nettoyage (notebook 01).
"""
import json
import math
import os
import struct

# ---------------------------------------------------------------- constantes du notebook 02
LOC = {1: "sur_passage", 2: "sur_passage", 3: "sur_passage", 4: "pres_passage_50m", 5: "traverse_ailleurs",
       6: "trottoir_accotement", 7: "chaussee_hors_traversee", 8: "chaussee_hors_traversee",
       9: "chaussee_hors_traversee", 99: "inconnu"}
MOV = {1: "traverse", 3: "traverse", 2: "traverse_masque", 4: "traverse_masque", 5: "immobile_chaussee",
       6: "immobile_chaussee", 7: "longe_chaussee", 8: "longe_chaussee", 99: "inconnu"}
ROAD = {1: "rond_point", 2: "sens_unique", 3: "double_voie", 6: "voie_simple", 7: "bretelle", 99: "inconnu"}

RAW_FIELDS = ["age_of_casualty", "sex_of_casualty", "hour", "day_of_week", "light_conditions",
              "weather_conditions", "road_surface_conditions", "urban_or_rural_area", "speed_limit",
              "road_type", "junction_detail", "number_of_vehicles", "casualty_imd_decile",
              "pedestrian_crossing", "pedestrian_location", "pedestrian_movement"]


def _f32(v):
    """Arrondi en float32, comme XGBoost (évite les écarts aux seuils de coupure)."""
    return struct.unpack("f", struct.pack("f", float(v)))[0]


def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- 1. nettoyage + ingénierie
def nettoyer(raw, pre):
    """Applique les règles du notebook 01 : codes inconnus -> valeur d'imputation."""
    unknown, fill = pre["codes_inconnus"], pre["valeurs_imputation"]
    out = {}
    for f in RAW_FIELDS:
        v = _num(raw.get(f))
        if v is not None and f in unknown and v in unknown[f]:
            v = None
        if f == "age_of_casualty" and v is not None and (v < 0 or v > 100):
            v = None
        if f == "hour" and v is not None and not 0 <= v <= 23:
            v = None
        if v is None:
            v = fill.get(f)
        out[f] = v
    return out


def ingenierie(c):
    """Recrée les variables du notebook 02 (§ 1) à partir des codes nettoyés."""
    h = int(c["hour"])
    slot = ("nuit" if h <= 6 else "pointe_matin" if h <= 9 else "journee" if h <= 15
            else "pointe_soir" if h <= 19 else "soiree")
    j = c["junction_detail"]
    feats = {
        "age_of_casualty": c["age_of_casualty"],
        "casualty_imd_decile": c["casualty_imd_decile"],
        "speed_limit": c["speed_limit"],
        "log_vehicles": math.log1p(c["number_of_vehicles"]),
        "is_male": int(c["sex_of_casualty"] == 1),
        "is_weekend": int(c["day_of_week"] in (1, 7)),
        "is_dark": int(c["light_conditions"] in (4, 5, 6, 7)),
        "is_dark_unlit": int(c["light_conditions"] in (5, 6)),
        "adverse_weather": int(c["weather_conditions"] in (2, 3, 5, 6, 7)),
        "wet_road": int(c["road_surface_conditions"] != 1),
        "is_urban": int(c["urban_or_rural_area"] == 1),
        "is_crossing_nearby": int(c["pedestrian_crossing"] not in (0, 99)),
        "time_slot": slot,
        "road_type_grp": ROAD.get(int(c["road_type"]), "autre"),
        "junction_grp": "hors_intersection" if j == 0 else "inconnu" if j == 99 else "intersection",
        "ped_location_grp": LOC.get(int(c["pedestrian_location"]), "non_pieton") if c["pedestrian_location"] is not None else "non_pieton",
        "ped_movement_grp": MOV.get(int(c["pedestrian_movement"]), "non_pieton") if c["pedestrian_movement"] is not None else "non_pieton",
    }
    return feats


def vecteur(feats, pre):
    """One-hot (avec modalité 'infrequent') puis standardisation, dans l'ordre des colonnes du modèle."""
    vals = {c: float(feats[c]) for c in pre["numeriques"] + pre["binaires"]}
    for nom, enc in pre["one_hot"].items():
        v = str(feats[nom])
        cols = {f"{nom}_{m}": 0.0 for m in enc["frequentes"]}
        if enc["rares"]:
            cols[f"{nom}_infrequent_sklearn"] = 0.0
        if v in enc["frequentes"]:
            cols[f"{nom}_{v}"] = 1.0
        elif enc["rares"]:                       # modalité rare ou jamais vue -> 'infrequent'
            cols[f"{nom}_infrequent_sklearn"] = 1.0
        vals.update(cols)
    return [(vals[c] - m) / s for c, m, s in zip(pre["colonnes"], pre["moyennes"], pre["ecarts_types"])]


def preparer(raw, pre):
    return vecteur(ingenierie(nettoyer(raw, pre)), pre)


# ---------------------------------------------------------------- 2. XGBoost en Python pur
class ArbresXGB:
    def __init__(self, path_json, n_arbres=None):
        j = json.load(open(path_json, encoding="utf-8"))
        L = j["learner"]
        base = float(str(L["learner_model_param"]["base_score"]).strip("[]"))
        self.base_margin = math.log(base / (1 - base))           # binary:logistic : base_score est une probabilité
        trees = L["gradient_booster"]["model"]["trees"]
        if n_arbres is None and "best_iteration" in L.get("attributes", {}):
            n_arbres = int(L["attributes"]["best_iteration"]) + 1
        self.trees = [{"l": t["left_children"], "r": t["right_children"], "f": t["split_indices"],
                       "c": [_f32(x) for x in t["split_conditions"]], "d": t["default_left"]}
                      for t in trees[:n_arbres]]
        self.feature_names = L.get("feature_names")

    def marge(self, x):
        x = [_f32(v) for v in x]
        s = self.base_margin
        for t in self.trees:
            n = 0
            while t["l"][n] != -1:
                v = x[t["f"][n]]
                if v is None or math.isnan(v):
                    n = t["l"][n] if t["d"][n] else t["r"][n]
                else:
                    n = t["l"][n] if v < t["c"][n] else t["r"][n]
            s += t["c"][n]                                         # feuille : split_conditions = valeur
        return s

    def proba(self, x):
        return 1 / (1 + math.exp(-self.marge(x)))


# ---------------------------------------------------------------- 3. interface pour le site
class Axe3:
    def __init__(self, dossier="export_django_axe3"):
        p = lambda f: os.path.join(dossier, f)
        self.meta31 = json.load(open(p("axe3_ds31_modele_meta.json"), encoding="utf-8"))
        self.xgb = ArbresXGB(p("axe3_ds31_modele_xgb.json"), self.meta31["n_arbres_utilises"])
        self.meta32 = json.load(open(p("axe3_ds32_clustering_meta.json"), encoding="utf-8"))

    # DS3.1 : probabilité que la victime soit un piéton plutôt qu'un conducteur
    def predire_pieton(self, raw):
        x = preparer(raw, self.meta31["pretraitement"])
        p = self.xgb.proba(x)
        s = self.meta31["seuil"]
        return {"proba_pieton": round(p, 4), "seuil": s,
                "prediction": "piéton" if p >= s else "conducteur",
                "taux_moyen_pietons": self.meta31["taux_pietons_train"]}

    # DS3.2 : profil (cluster K-Means) d'un piéton blessé
    def profil_pieton(self, raw):
        m = self.meta32
        k, dist = assigner_cluster(preparer(raw, m["pretraitement"]), m)
        prof = m["profils"][k]
        return {"profil": prof["profil"], "nom": prof["nom"], "taux_ksi_pct": prof["taux_ksi_pct"],
                "part_pietons_pct": prof["part_pietons_pct"], "traits": prof["traits_distinctifs"],
                "distance_centre": round(dist, 3)}


def assigner_cluster(z, meta32):
    """Projection sur les axes de l'ACP puis centre K-Means le plus proche (distance euclidienne)."""
    zc = [a - b for a, b in zip(z, meta32["acp"]["moyenne"])]
    p = [sum(w * v for w, v in zip(comp, zc)) for comp in meta32["acp"]["composantes"]]
    d = [sum((a - b) ** 2 for a, b in zip(p, c)) for c in meta32["centres"]]
    k = min(range(len(d)), key=d.__getitem__)
    return k, math.sqrt(d[k])
