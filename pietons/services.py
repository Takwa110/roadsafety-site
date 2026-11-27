"""Axe 3 (Eya) : usagers vulnérables, les piétons.

DS 3.1 : la victime est-elle un piéton ou un conducteur ? (XGBoost, axe3_predict.py)
DS 3.2 : profils K-Means des piétons blessés et leur taux de KSI.
Fichiers lus dans pietons/data (export_django_axe3 d'Eya), en Python pur.
"""
import csv
import json
from functools import lru_cache
from pathlib import Path

from hotspots.services import ville_proche

from .axe3_predict import Axe3

DATA_DIR = Path(__file__).resolve().parent / "data"

# Noms courts des 8 profils (les noms d'Eya restent affichés en sous-titre)
NOMS_PROFILS = {1: "Marcheurs au bord de la route", 2: "Jeunes masqués par un véhicule",
                3: "Traversée hors passage", 4: "Sur ou près d'un passage piéton",
                5: "Immobiles sur la chaussée", 6: "Aux ronds-points", 7: "Mouvement non renseigné",
                8: "Rues à sens unique"}
ROUTES = {"bretelle": "Bretelle", "double_voie": "Chaussées séparées", "rond_point": "Rond-point",
          "sens_unique": "Sens unique", "voie_simple": "Chaussée unique"}
VARS_31 = [("age", "Âge"), ("heure", "Heure"), ("jour", "Jour"), ("lumiere", "Lumière"), ("meteo", "Météo"),
           ("vitesse", "Vitesse limite"), ("route", "Type de route"), ("zone", "Zone")]
VARS_32 = [("age", "Âge"), ("heure", "Heure"), ("lumiere", "Lumière"), ("vitesse", "Vitesse limite"),
           ("zone", "Zone"), ("localisation", "Position"), ("mouvement", "Mouvement"), ("passage", "Passage piéton")]
VAR_ACP = {"age_of_casualty": "Âge", "casualty_imd_decile": "Défavorisation (IMD)", "speed_limit": "Vitesse limite",
           "log_vehicles": "Nombre de véhicules", "is_male": "Homme", "is_weekend": "Week-end", "is_dark": "Nuit",
           "is_dark_unlit": "Nuit sans éclairage", "adverse_weather": "Mauvais temps", "wet_road": "Chaussée humide",
           "is_urban": "Agglomération", "is_crossing_nearby": "Passage proche",
           "time_slot_journee": "Journée", "time_slot_nuit": "Nuit (0-6 h)", "time_slot_pointe_matin": "Pointe du matin",
           "time_slot_pointe_soir": "Pointe du soir", "time_slot_soiree": "Soirée",
           "road_type_grp_bretelle": "Bretelle", "road_type_grp_double_voie": "Chaussées séparées",
           "road_type_grp_rond_point": "Rond-point", "road_type_grp_sens_unique": "Sens unique",
           "road_type_grp_voie_simple": "Chaussée unique", "junction_grp_hors_intersection": "Hors intersection",
           "ped_location_grp_chaussee_hors_traversee": "Sur la chaussée sans traverser",
           "ped_location_grp_pres_passage_50m": "Près d'un passage", "ped_location_grp_sur_passage": "Sur un passage",
           "ped_location_grp_traverse_ailleurs": "Traverse ailleurs",
           "ped_location_grp_trottoir_accotement": "Trottoir ou accotement",
           "ped_movement_grp_immobile_chaussee": "Immobile", "ped_movement_grp_inconnu": "Mouvement inconnu",
           "ped_movement_grp_longe_chaussee": "Longe la chaussée", "ped_movement_grp_traverse": "Traverse",
           "ped_movement_grp_traverse_masque": "Traverse masqué",
           "piéton (illustrative)": "Piéton (illustrative)", "KSI (illustrative)": "KSI (illustrative)"}

# Formulaire : codes STATS19 (LISEZMOI d'Eya)
CHOIX = {
    "sex_of_casualty": [("1", "Homme"), ("2", "Femme")],
    "day_of_week": [("2", "Lundi"), ("3", "Mardi"), ("4", "Mercredi"), ("5", "Jeudi"), ("6", "Vendredi"),
                    ("7", "Samedi"), ("1", "Dimanche")],
    "light_conditions": [("1", "Jour"), ("4", "Nuit, éclairage allumé"), ("5", "Nuit, éclairage éteint"),
                         ("6", "Nuit, sans éclairage")],
    "weather_conditions": [("1", "Beau temps"), ("2", "Pluie"), ("3", "Neige"), ("7", "Brouillard"),
                           ("4", "Beau temps, vent fort"), ("5", "Pluie, vent fort")],
    "road_surface_conditions": [("1", "Sèche"), ("2", "Mouillée"), ("3", "Neige"), ("4", "Verglas"), ("5", "Inondée")],
    "urban_or_rural_area": [("1", "En agglomération"), ("2", "Hors agglomération")],
    "speed_limit": [(str(v), f"{v} mph") for v in (20, 30, 40, 50, 60, 70)],
    "road_type": [("6", "Chaussée unique"), ("3", "Chaussées séparées"), ("1", "Rond-point"), ("2", "Sens unique"),
                  ("7", "Bretelle")],
    "junction_detail": [("0", "Hors intersection"), ("13", "Intersection en T"), ("16", "Carrefour"),
                        ("17", "Plus de 4 branches"), ("18", "Entrée privée"), ("19", "Autre intersection")],
    "pedestrian_crossing": [("0", "Aucun à moins de 50 m"), ("13", "Passage zébré"),
                            ("14", "Feu piéton"), ("15", "Phase piéton d'un feu"), ("17", "Refuge central"),
                            ("16", "Passerelle ou souterrain"), ("11", "Patrouille scolaire")],
    "pedestrian_location": [("5", "Traverse ailleurs sur la chaussée"), ("1", "Sur un passage piéton"),
                            ("4", "À moins de 50 m d'un passage"), ("6", "Sur le trottoir ou l'accotement"),
                            ("9", "Sur la chaussée sans traverser"), ("7", "Sur un refuge ou terre-plein")],
    "pedestrian_movement": [("1", "Traverse (côté trottoir)"), ("3", "Traverse (côté opposé)"),
                            ("2", "Traverse, masqué par un véhicule"), ("5", "Immobile sur la chaussée"),
                            ("7", "Marche face au trafic"), ("8", "Marche dos au trafic"), ("9", "Inconnu")],
}
LIBELLES = {"sex_of_casualty": "Sexe", "day_of_week": "Jour", "light_conditions": "Lumière",
            "weather_conditions": "Météo", "road_surface_conditions": "Chaussée", "urban_or_rural_area": "Zone",
            "speed_limit": "Vitesse limite", "road_type": "Type de route", "junction_detail": "Intersection",
            "pedestrian_crossing": "Passage piéton", "pedestrian_location": "Position du piéton",
            "pedestrian_movement": "Mouvement du piéton"}
CURSEURS = {"age_of_casualty": ("Âge de la victime", 0, 100, 35), "hour": ("Heure", 0, 23, 17),
            "number_of_vehicles": ("Véhicules impliqués", 1, 5, 1)}
DEFAUTS = {"sex_of_casualty": "1", "day_of_week": "3", "light_conditions": "1", "weather_conditions": "1",
           "road_surface_conditions": "1", "urban_or_rural_area": "1", "speed_limit": "30", "road_type": "6",
           "junction_detail": "0", "pedestrian_crossing": "0", "pedestrian_location": "5", "pedestrian_movement": "1"}
SCENARIOS = [
    ("Écolier, sortie de classe", {"age_of_casualty": 9, "hour": 15, "speed_limit": "20", "pedestrian_crossing": "0",
                                    "pedestrian_location": "5", "pedestrian_movement": "2", "light_conditions": "1",
                                    "urban_or_rural_area": "1", "number_of_vehicles": 1}),
    ("Senior, soir d'hiver", {"age_of_casualty": 78, "hour": 18, "sex_of_casualty": "2", "light_conditions": "4",
                              "weather_conditions": "2", "road_surface_conditions": "2", "speed_limit": "30",
                              "pedestrian_crossing": "13", "pedestrian_location": "1", "pedestrian_movement": "1",
                              "number_of_vehicles": 1}),
    ("Route de campagne, nuit", {"age_of_casualty": 30, "hour": 23, "light_conditions": "6", "speed_limit": "60",
                                 "urban_or_rural_area": "2", "pedestrian_location": "9", "pedestrian_movement": "8",
                                 "pedestrian_crossing": "0", "number_of_vehicles": 1}),
    ("Choc entre deux voitures", {"age_of_casualty": 35, "hour": 8, "speed_limit": "40", "number_of_vehicles": 2,
                                  "road_type": "3", "junction_detail": "16"}),
]


def _fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def lire(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return []
    with open(chemin, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lire_json(nom):
    with open(DATA_DIR / nom, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def poids_positif():
    """scale_pos_weight de l'entraînement : sert à recalibrer la probabilité."""
    obj = lire_json("axe3_ds31_modele_xgb.json")["learner"]["objective"]
    return float(obj.get("reg_loss_param", {}).get("scale_pos_weight", 1))


@lru_cache(maxsize=1)
def modele():
    return Axe3(str(DATA_DIR))


def _serie(prefixe, cle, colonne_n, colonne_taux):
    lignes = lire(f"{prefixe}_{cle}.csv")
    lib = (lambda r: ROUTES.get(r["code"], r["modalite"])) if cle == "route" else (lambda r: r["modalite"])
    return {"labels": [lib(r) for r in lignes], "taux": [float(r[colonne_taux]) for r in lignes],
            "n": [int(r[colonne_n]) for r in lignes]}


@lru_cache(maxsize=1)
def donnees():
    d = {}
    m31 = lire_json("axe3_ds31_modele_meta.json")
    m32 = lire_json("axe3_ds32_clustering_meta.json")
    d["taux_pietons"] = round(m31["taux_pietons_train"] * 100, 1)
    d["taux_pietons_fr"] = _fr(d["taux_pietons"])
    d["taux_ksi"] = round(m32["taux_ksi_moyen_pct"], 1)
    d["taux_ksi_fr"] = _fr(d["taux_ksi"])
    d["scores"] = {k: _fr(v, 3) for k, v in m31["scores_test"].items()}
    d["f1"] = _fr(m31["scores_test"]["F1 test (seuil)"], 2)
    d["seuil"] = _fr(m31["seuil"], 3)
    d["n_arbres"] = m31["n_arbres_utilises"]
    d["k"] = m32["K"]
    d["silhouette"] = _fr(m32["silhouette"], 3)
    d["variance_acp"] = _fr(m32["variance_acp_conservee"] * 100, 0)

    zone = {r["code"]: r for r in lire("axe3_ds31_pieton_par_zone.csv")}
    d["n_victimes"] = _fr(sum(int(r["n_victimes"]) for r in zone.values()), 0)
    d["n_pietons"] = _fr(sum(int(r["n_pietons"]) for r in zone.values()), 0)
    age = lire("axe3_ds31_pieton_par_age.csv")
    d["enfants"] = _fr(float(age[0]["part_pietons_pct"]), 0) if age else "?"
    ksi_age = lire("axe3_ds32_ksi_par_age.csv")
    d["seniors_ksi"] = _fr(float(ksi_age[-1]["taux_ksi_pct"]), 0) if ksi_age else "?"
    vit = {r["code"]: r for r in lire("axe3_ds32_ksi_par_vitesse.csv")}
    d["ksi_20"] = _fr(float(vit["20"]["taux_ksi_pct"]), 0)
    d["ksi_70"] = _fr(float(vit["70"]["taux_ksi_pct"]), 0)
    lum = {r["code"]: r for r in lire("axe3_ds32_ksi_par_lumiere.csv")}
    d["ksi_jour"] = _fr(float(lum["1"]["taux_ksi_pct"]), 0)
    d["ksi_noir"] = _fr(float(lum["6"]["taux_ksi_pct"]), 0)

    graph = {"ds31": {c: _serie("axe3_ds31_pieton_par", c, "n_victimes", "part_pietons_pct") for c, _ in VARS_31},
             "ds32": {c: _serie("axe3_ds32_ksi_par", c, "n_pietons", "taux_ksi_pct") for c, _ in VARS_32},
             "ref31": d["taux_pietons"], "ref32": d["taux_ksi"]}

    # ----- modèles DS 3.1
    mods = []
    for r in lire("axe3_ds31_comparaison_modeles.csv"):
        mods.append({"nom": r["modèle"], "famille": r["famille"], "f1": float(r["F1 test (seuil)"]),
                     "f1_fr": _fr(float(r["F1 test (seuil)"]), 3), "auc_fr": _fr(float(r["ROC-AUC"]), 3),
                     "pr_fr": _fr(float(r["PR-AUC"]), 3), "rappel_fr": _fr(float(r["rappel"]), 3),
                     "prec_fr": _fr(float(r["précision"]), 3), "ecart_fr": _fr(abs(float(r["écart train−test"])), 3),
                     "temps": _fr(float(r["temps (s)"]), 1), "retenu": r["modèle"] == "XGBoost (réglé)"})
    d["modeles"] = mods
    imp = lire("axe3_ds31_importance_variables.csv")[:10]
    graph["importance"] = {"labels": [VAR_ACP.get(r["variable"], r["variable"]) for r in imp],
                           "xgb": [round(float(r["xgboost_gain"]) * 100, 1) for r in imp]}
    d["imp_vehicules"] = _fr(float(imp[0]["xgboost_gain"]) * 100, 0) if imp else "?"

    for jeu in ("ds31", "ds32"):
        var = lire(f"axe3_{jeu}_acp_variance.csv")
        cer = lire(f"axe3_{jeu}_acp_cercle.csv")
        graph[f"acp_{jeu}"] = {
            "labels": [r["composante"] for r in var], "vp": [float(r["valeur_propre"]) for r in var],
            "cercle": [{"nom": VAR_ACP.get(r["variable"], r["variable"]), "x": float(r["CP1"]), "y": float(r["CP2"]),
                        "illus": r["type"] == "illustrative"} for r in cer]}
        d[f"acp_{jeu}"] = {"plan": _fr(float(var[1]["pct_cumule"]), 1), "kaiser": sum(float(r["valeur_propre"]) > 1 for r in var)}

    # ----- profils DS 3.2
    profils = []
    for r in lire("axe3_ds32_clusters_profils.csv"):
        k = int(r["profil"])
        profils.append({"id": k, "titre": NOMS_PROFILS.get(k, r["nom"]), "nom": r["nom"],
                        "part": _fr(float(r["part_pietons_pct"]), 1), "ksi": _fr(float(r["taux_ksi_pct"]), 0),
                        "ksi_num": float(r["taux_ksi_pct"]), "effectif": _fr(int(r["effectif"]), 0),
                        "age": _fr(float(r["age_moyen"]), 0), "nuit": _fr(float(r["pct_nuit"]), 0),
                        "traits": [t.strip() for t in r["traits_distinctifs"].split(";")],
                        "w": round(float(r["taux_ksi_pct"]) / 40 * 100, 1)})
    d["profils"] = profils
    ck = lire("axe3_ds32_choix_k.csv")
    graph["choix_k"] = {"k": [int(r["k"]) for r in ck], "silhouette": [float(r["silhouette"]) for r in ck],
                        "inter": [float(r["part_inertie_inter_pct"]) for r in ck], "retenu": d["k"]}
    graph["nuage"] = [[float(r["CP1"]), float(r["CP2"]), int(r["profil"]), int(r["KSI"])]
                      for r in lire("axe3_ds32_clusters_carte.csv")]
    graph["noms_profils"] = {p["id"]: p["titre"] for p in profils}

    # ----- carte
    grille = [[float(r["lat_carre"]), float(r["lon_carre"]), int(r["n_pietons"]), float(r["taux_ksi_pietons_pct"]),
               float(r["part_pietons_pct"]), int(r["n_ksi_pietons"])] for r in lire("axe3_carte_grille.csv")]
    graph["grille"] = grille
    graph["tues"] = [[round(float(r["latitude"]), 4), round(float(r["longitude"]), 4), r["collision_year"],
                      r["hour"], r["lumiere"], int(float(r["age_of_casualty"])) if r["age_of_casualty"] else None,
                      int(float(r["speed_limit"])) if r["speed_limit"] else None, r["zone"]]
                     for r in lire("axe3_carte_pietons_tues.csv")]
    d["n_tues"] = _fr(len(graph["tues"]), 0)
    gros = [g for g in grille if g[2] >= 200]
    d["carres_pietons"] = [{"lieu": ville_proche(g[0], g[1]), "part": _fr(g[4], 0), "n": _fr(g[2], 0),
                            "lat": g[0], "lon": g[1]} for g in sorted(gros, key=lambda g: -g[4])[:5]]
    d["carres_ksi"] = [{"lieu": ville_proche(g[0], g[1]), "ksi": _fr(g[3], 0), "n": _fr(g[2], 0),
                        "lat": g[0], "lon": g[1]} for g in sorted(gros, key=lambda g: -g[3])[:5]]
    ages = [t[5] for t in graph["tues"] if t[5] is not None]
    d["tues_65"] = _fr(sum(a >= 65 for a in ages) / len(ages) * 100, 0) if ages else "?"
    return d, graph


def champs():
    sel = [{"nom": n, "libelle": LIBELLES[n], "type": "select", "choix": CHOIX[n], "defaut": DEFAUTS[n]}
           for n in CHOIX]
    cur = [{"nom": n, "libelle": l, "type": "range", "min": a, "max": b, "defaut": v}
           for n, (l, a, b, v) in CURSEURS.items()]
    victime = cur[:1] + [c for c in sel if c["nom"] == "sex_of_casualty"]
    contexte = cur[1:] + [c for c in sel if c["nom"] not in ("sex_of_casualty", "pedestrian_crossing",
                                                              "pedestrian_location", "pedestrian_movement")]
    pieton = [c for c in sel if c["nom"] in ("pedestrian_crossing", "pedestrian_location", "pedestrian_movement")]
    return victime, contexte, pieton


def simuler(data):
    saisie = {}
    for nom in list(CHOIX) + list(CURSEURS):
        v = data.get(nom)
        saisie[nom] = v if v not in (None, "") else (DEFAUTS.get(nom) or CURSEURS[nom][3])
    a = modele()
    r31 = a.predire_pieton(saisie)
    p = r31["proba_pieton"]
    w = poids_positif()
    cote = p / (1 - p) / w if p < 1 else 1e9
    p_cal = cote / (1 + cote)
    r32 = a.profil_pieton(saisie)
    return {"proba": p, "proba_fr": _fr(p, 3), "cal": round(p_cal * 100, 1), "cal_fr": _fr(p_cal * 100, 0),
            "pieton": r31["prediction"] == "piéton", "seuil_fr": _fr(r31["seuil"], 3),
            "profil": r32["profil"], "titre": NOMS_PROFILS.get(r32["profil"], r32["nom"]), "nom": r32["nom"],
            "ksi_fr": _fr(r32["taux_ksi_pct"], 0), "ksi": r32["taux_ksi_pct"], "traits": r32["traits"]}
