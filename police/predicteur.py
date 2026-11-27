"""DS 7.2 : prédiction de la présence policière en Python pur.

Reproduit le prétraitement scikit-learn exporté par Manar (preprocessing.json) :
  - numériques : imputation médiane puis standardisation
  - catégorielles : imputation mode, One-Hot (catégories rares -> colonne *_infrequent_sklearn), standardisation
  - police_force : encodage fréquentiel puis standardisation
puis parcourt les arbres de xgb_police.json (objectif binary:logistic).
"""
import json
import math
from functools import lru_cache
from pathlib import Path

from risque_vehicule.xgb_pur import ModeleXGBPur

DATA_DIR = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=1)
def prep():
    with open(DATA_DIR / "preprocessing.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def poids_positif():
    """scale_pos_weight utilisé à l'entraînement (pour recalibrer la probabilité)."""
    with open(DATA_DIR / "xgb_police.json", encoding="utf-8") as f:
        obj = json.load(f)["learner"]["objective"]
    return float(obj.get("reg_loss_param", {}).get("scale_pos_weight", 1))


@lru_cache(maxsize=1)
def modele():
    with open(DATA_DIR / "xgb_police.json", encoding="utf-8") as f:
        base = json.load(f)["learner"]["learner_model_param"]["base_score"]
    p0 = float(str(base).strip("[]"))
    marge0 = math.log(p0 / (1 - p0))            # base_score est stocké en probabilité
    return ModeleXGBPur(DATA_DIR / "xgb_police.json", 1, [marge0])


def vecteur(entree):
    """entree : dict des variables brutes (mêmes noms que dans le script de Manar)."""
    P = prep()
    feats = P["features"]
    x = dict.fromkeys(feats, 0.0)

    # numériques
    num = P["num"]
    for i, c in enumerate(num["cols"]):
        v = entree.get(c)
        v = num["median"][i] if v is None else float(v)
        x[c] = (v - num["mean"][i]) / num["scale"][i]

    # catégorielles One-Hot : 0/1 puis standardisation colonne par colonne
    cat = P["cat"]
    n_num, n_freq = len(num["cols"]), len(P["freq"]["cols"])
    sorties_cat = feats[n_num:len(feats) - n_freq]
    brut = dict.fromkeys(sorties_cat, 0.0)
    for i, c in enumerate(cat["cols"]):
        v = entree.get(c)
        v = cat["mode"][i] if v in (None, "") else str(v)
        if v in cat["infrequent"][i]:
            cle = f"{c}_infrequent_sklearn"
        else:
            cle = f"{c}_{v}"
        if cle in brut:
            brut[cle] = 1.0
    for j, col in enumerate(sorties_cat):
        x[col] = (brut[col] - cat["mean"][j]) / cat["scale"][j]

    # encodage fréquentiel
    fq = P["freq"]
    for i, c in enumerate(fq["cols"]):
        freq = fq["maps"][i].get(str(entree.get(c)), 0.0)
        x[f"{c}_freq"] = (freq - fq["mean"][i]) / fq["scale"][i]

    return [x[f] for f in feats]


def probabilite(entree):
    """Renvoie (probabilité brute du modèle, probabilité recalibrée).

    Le modèle a été entraîné avec scale_pos_weight = w : ses cotes sont multipliées par w.
    On divise donc la cote par w pour retrouver une probabilité à l'échelle réelle.
    """
    m = modele().marges(vecteur(entree))[0]
    brute = 1 / (1 + math.exp(-m))
    cote = math.exp(m) / poids_positif()
    return brute, cote / (1 + cote)
