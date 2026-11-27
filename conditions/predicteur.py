"""DS 2.1 (Islem) : niveau de risque d'un tronçon en Python pur.

Modèle : axe2_xgb.json (XGBoost binary:logistic, 300 arbres, 36 colonnes).
Encodage : speed_limit brut (20 à 70), les autres variables en One-Hot <variable>_<modalite>.
Seuils d'Islem sur la probabilité brute : < 0,4623 Faible, < 0,5103 Moyen, sinon Élevé.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

from risque_vehicule.xgb_pur import ModeleXGBPur

DATA_DIR = Path(__file__).resolve().parent / "data"
FICHIER = DATA_DIR / "axe2_xgb.json"
SEUIL_MOYEN, SEUIL_ELEVE = 0.4623, 0.5103
VARIABLES = ["road_type", "junction_detail", "carriageway_hazards", "weather_conditions",
             "light_conditions", "road_surface_conditions", "urban_or_rural_area"]


@lru_cache(maxsize=1)
def _meta():
    with open(FICHIER, encoding="utf-8") as f:
        L = json.load(f)["learner"]
    p0 = float(str(L["learner_model_param"]["base_score"]).strip("[]"))
    w = float(L["objective"].get("reg_loss_param", {}).get("scale_pos_weight", 1))
    return L["feature_names"], math.log(p0 / (1 - p0)), w


@lru_cache(maxsize=1)
def modele():
    _, marge0, _ = _meta()
    return ModeleXGBPur(FICHIER, 1, [marge0])


def colonnes():
    return _meta()[0]


def modalites():
    """{variable: [modalités]} lu directement dans les noms de colonnes du modèle."""
    m = {v: [] for v in VARIABLES}
    for c in colonnes():
        for v in VARIABLES:
            if c.startswith(v + "_"):
                m[v].append(c[len(v) + 1:])
    return m


def vecteur(entree):
    x = []
    for c in colonnes():
        if c == "speed_limit":
            x.append(float(entree.get("speed_limit", 30)))
            continue
        v = next(v for v in VARIABLES if c.startswith(v + "_"))
        x.append(1.0 if entree.get(v) == c[len(v) + 1:] else 0.0)
    return x


def proba_vecteur(x):
    m = modele().marges(x)[0]
    return 1 / (1 + math.exp(-m))


def niveau(p):
    return "Faible" if p < SEUIL_MOYEN else ("Moyen" if p < SEUIL_ELEVE else "Eleve")


def predire(entree):
    """Renvoie (probabilité brute du modèle, probabilité recalibrée, niveau)."""
    p = proba_vecteur(vecteur(entree))
    w = _meta()[2]
    cote = p / (1 - p) / w                     # le modèle a été entraîné avec scale_pos_weight = w
    return p, cote / (1 + cote), niveau(p)
