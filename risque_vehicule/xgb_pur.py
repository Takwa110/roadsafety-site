"""Prédiction XGBoost en Python pur (sans numpy / pandas / xgboost).

Lit le fichier modele_xgb.json (xgb_model.save_model) et parcourt les arbres.
Utile quand les DLL compilées sont bloquées sur le poste (Device Guard / AppLocker).
"""
import json
import math
import struct


def _f32(v):
    """XGBoost compare en float32 : on reproduit la même précision."""
    return struct.unpack("f", struct.pack("f", float(v)))[0]


class ModeleXGBPur:
    def __init__(self, chemin, n_classes, marge_base=None):
        with open(chemin, encoding="utf-8") as f:
            m = json.load(f)
        gb = m["learner"]["gradient_booster"]
        modele = gb["model"] if "model" in gb else gb["gbtree"]["model"]
        # Seuils convertis en float32 : le JSON les écrit en décimal raccourci,
        # une relecture en float64 ferait basculer les valeurs égales au seuil.
        self.arbres = [
            (t["left_children"], t["right_children"], t["split_indices"],
             [_f32(c) for c in t["split_conditions"]])
            for t in modele["trees"]
        ]
        self.classe_arbre = modele["tree_info"]
        self.n_classes = n_classes
        self.marge_base = list(marge_base) if marge_base else [0.0] * n_classes

    def marges(self, x):
        x = [_f32(v) for v in x]
        sortie = list(self.marge_base)
        for (gauche, droite, idx, cond), k in zip(self.arbres, self.classe_arbre):
            n = 0
            while gauche[n] != -1:
                n = gauche[n] if x[idx[n]] < cond[n] else droite[n]
            sortie[k] += cond[n]          # pour une feuille, split_conditions = valeur de la feuille
        return sortie

    def predict_proba(self, x):
        m = self.marges(x)
        mx = max(m)
        e = [math.exp(v - mx) for v in m]
        s = sum(e)
        return [v / s for v in e]
