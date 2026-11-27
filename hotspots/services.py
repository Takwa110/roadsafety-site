"""Axe 6 : hotspots d'accidents graves et planification des patrouilles (lecture des exports Colab/Kaggle)."""
import csv
import math
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

JOURS = {1: "Dimanche", 2: "Lundi", 3: "Mardi", 4: "Mercredi", 5: "Jeudi", 6: "Vendredi", 7: "Samedi"}
ORDRE_JOURS = [2, 3, 4, 5, 6, 7, 1]   # lundi -> dimanche

ROUTES = {1: "rond-point", 2: "rue à sens unique", 3: "route à chaussées séparées",
          6: "route à chaussée unique", 7: "bretelle", 9: "inconnu", 12: "sens unique ou bretelle"}
JONCTIONS = {0: "hors intersection", 1: "rond-point", 3: "intersection en T", 13: "intersection en T",
             16: "carrefour", 17: "carrefour à plus de 4 branches", 18: "sortie de propriété privée",
             19: "autre intersection"}

# Grandes villes pour situer chaque hotspot (nom, latitude, longitude)
VILLES = [
    ("Londres", 51.507, -0.128), ("Birmingham", 52.486, -1.890), ("Manchester", 53.481, -2.243),
    ("Liverpool", 53.408, -2.991), ("Leeds", 53.800, -1.549), ("Sheffield", 53.381, -1.470),
    ("Bristol", 51.455, -2.588), ("Newcastle", 54.978, -1.618), ("Nottingham", 52.954, -1.158),
    ("Leicester", 52.637, -1.140), ("Coventry", 52.407, -1.512), ("Bradford", 53.796, -1.759),
    ("Stoke-on-Trent", 53.003, -2.180), ("Southampton", 50.910, -1.404), ("Portsmouth", 50.820, -1.088),
    ("Plymouth", 50.376, -4.143), ("Exeter", 50.718, -3.534), ("Norwich", 52.630, 1.297),
    ("Cambridge", 52.205, 0.122), ("Oxford", 51.752, -1.258), ("Reading", 51.454, -0.978),
    ("Brighton", 50.823, -0.137), ("Canterbury", 51.280, 1.079), ("Ipswich", 52.057, 1.148),
    ("Peterborough", 52.573, -0.241), ("Northampton", 52.240, -0.903), ("Milton Keynes", 52.041, -0.759),
    ("Lincoln", 53.230, -0.540), ("Hull", 53.745, -0.336), ("York", 53.960, -1.087),
    ("Middlesbrough", 54.574, -1.235), ("Carlisle", 54.892, -2.934), ("Lancaster", 54.047, -2.801),
    ("Preston", 53.763, -2.703), ("Chester", 53.193, -2.893), ("Shrewsbury", 52.707, -2.754),
    ("Hereford", 52.056, -2.716), ("Gloucester", 51.865, -2.238), ("Swindon", 51.556, -1.780),
    ("Bournemouth", 50.720, -1.880), ("Taunton", 51.015, -3.106), ("Truro", 50.263, -5.051),
    ("Cardiff", 51.481, -3.179), ("Swansea", 51.621, -3.944), ("Aberystwyth", 52.415, -4.083),
    ("Bangor", 53.227, -4.129), ("Glasgow", 55.864, -4.252), ("Édimbourg", 55.953, -3.188),
    ("Aberdeen", 57.150, -2.094), ("Dundee", 56.462, -2.971), ("Inverness", 57.478, -4.224),
    ("Dumfries", 55.070, -3.605), ("Perth", 56.396, -3.437),
]


def ville_proche(lat, lon):
    def d(v):
        dy = (lat - v[1]) * 111
        dx = (lon - v[2]) * 111 * math.cos(math.radians(lat))
        return math.hypot(dx, dy)
    v = min(VILLES, key=d)
    km = d(v)
    return v[0] if km < 12 else f"{round(km)} km de {v[0]}"


def lire(nom):
    chemin = DATA_DIR / nom
    if not chemin.exists():
        return None
    with open(chemin, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _fr(v, d=1):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def _nom_profil(p):
    route = int(float(p["route_dominante"]))
    jonction = int(float(p["jonction_dominante"]))
    urbain = float(p["part_urbain"])
    if route == 1:
        return "Ronds-points"
    if route == 3:
        return "Voies rapides à chaussées séparées"
    if route in (2, 7, 12):
        return "Sens uniques et bretelles"
    if jonction == 0:
        return "Rues de ville hors intersection" if urbain > 0.5 else "Routes de campagne hors intersection"
    pluriels = {1: "Ronds-points", 3: "Intersections en T", 13: "Intersections en T", 16: "Carrefours",
                17: "Carrefours à plus de 4 branches", 18: "Sorties de propriétés privées",
                19: "Autres intersections"}
    return pluriels.get(jonction, "Intersections")


def donnees():
    d = {}

    # ---------- hotspots (DS 6.1)
    hs = lire("hotspots.csv")
    if hs:
        hot = []
        for r in hs:
            lat, lon = float(r["lat"]), float(r["lon"])
            hot.append({
                "id": int(float(r["hotspot"])), "rang": int(float(r["rang"])),
                "lat": round(lat, 4), "lon": round(lon, 4),
                "rayon_km": round(max(float(r["rayon_km"]), 1.0), 1),
                "ksi_an": round(float(r["ksi_par_an"])), "mortels_an": round(float(r["mortels_par_an"])),
                "taux_ksi": round(100 * float(r["taux_ksi"]), 1),
                "densite": round(float(r["densite_ksi_km2"]), 2),
                "densite_fr": f"{float(r['densite_ksi_km2']):.1f}".replace(".", ","),
                "lieu": ville_proche(lat, lon),
            })
        hot.sort(key=lambda h: h["rang"])
        d["hotspots"] = hot
        d["top"] = hot[:10]
        tot = sum(h["ksi_an"] for h in hot)
        top5 = sum(h["ksi_an"] for h in hot[:5])
        d["hot_resume"] = {"n": len(hot), "ksi_an": _fr(tot, 0), "top5_pct": _fr(100 * top5 / tot if tot else 0),
                           "premier": hot[0]["lieu"] if hot else ""}

    # ---------- heatmap jour x heure (volet temporel)
    hm = lire("heatmap_heure_jour.csv")
    if hm:
        par_jour = {int(float(r["day_of_week"])): r for r in hm}
        mx = max(float(v) for r in hm for k, v in r.items() if k != "day_of_week") or 1
        lignes, pic = [], (0, None, None)
        for j in ORDRE_JOURS:
            r = par_jour.get(j, {})
            cellules = []
            for h in range(24):
                v = float(r.get(str(h), r.get(f"{h}.0", 0)) or 0)
                cellules.append({"h": h, "v": _fr(v), "p": round(100 * v / mx)})
                if v > pic[0]:
                    pic = (v, JOURS[j], h)
            lignes.append({"jour": JOURS[j], "court": JOURS[j][:3], "cellules": cellules})
        d["heatmap"] = lignes
        d["heatmap_pic"] = {"jour": pic[1], "heure": pic[2], "v": _fr(pic[0])}

    # ---------- plan de patrouilles (DS 6.2)
    pt = lire("patrouilles.csv")
    if pt:
        plan = []
        for r in pt:
            lat, lon = float(r["lat"]), float(r["lon"])
            plan.append({"rang": int(r["rang"]), "hotspot": int(float(r["hotspot"])),
                         "lat": round(lat, 4), "lon": round(lon, 4), "lieu": ville_proche(lat, lon),
                         "creneau": r["creneau"], "jours": r["jours"],
                         "ksi_an": float(r["ksi_couverts_par_an"]),
                         "cumul": float(r["couverture_cumulee_pct"])})
        d["patrouilles"] = plan
        paliers = {}
        for cible in (10, 25, 50):
            p = next((x for x in plan if x["cumul"] >= cible), None)
            if p:
                paliers[str(cible)] = p["rang"]
        d["paliers"] = paliers
        d["couverture_max"] = _fr(plan[-1]["cumul"]) if plan else "0"

    # ---------- profils de collisions (ACP + K-means de Yassmine)
    pr = lire("profil_clusters_kmeans.csv")
    if pr:
        prof = []
        for p in pr:
            prof.append({"cluster": p["cluster"], "nom": _nom_profil(p),
                         "part": _fr(float(p["part_%"])), "ksi": float(p["taux_ksi"]) * 100,
                         "mortel": float(p["taux_mortel"]) * 100,
                         "vitesse": round(float(p["vitesse_limite_moy"])),
                         "urbain": round(100 * float(p["part_urbain"]))})
        prof.sort(key=lambda x: x["ksi"], reverse=True)
        mx = max(x["ksi"] for x in prof) or 1
        for x in prof:
            x["w"] = round(100 * x["ksi"] / mx, 1)
            x["ksi_fr"] = _fr(x["ksi"])
            x["mortel_fr"] = _fr(x["mortel"], 1)
        d["profils"] = prof
        d["profil_pire"] = prof[0]
        d["profil_moins"] = prof[-1]

    # ---------- XGBoost KSI
    xg = lire("xgboost_comparaison.csv")
    if xg:
        d["xgboost"] = [{"modele": r["modèle"], "auc": _fr(float(r["ROC-AUC"]), 3),
                         "prauc": _fr(float(r["PR-AUC"]), 3), "precision": _fr(float(r["précision"]), 3),
                         "rappel": _fr(float(r["rappel"]), 3), "f1": _fr(float(r["F1"]), 3)} for r in xg]

    # ---------- qualité des données
    vm = lire("rapport_valeurs_manquantes.csv")
    if vm:
        mx = max(int(r["avant"]) for r in vm) or 1
        d["manquantes"] = [{"col": r["colonne"], "avant": _fr(int(r["avant"]), 0),
                            "w": round(100 * int(r["avant"]) / mx, 1)} for r in vm]
    imp = lire("rapport_imputation.csv")
    if imp:
        d["imputation"] = [{"col": r["colonne"], "n": _fr(int(r["remplies"]), 0),
                            "methode": r["methode"].split(" (")[0] if r["methode"].startswith("mode") else r["methode"],
                            "acc": _fr(100 * float(r["exactitude_test"]), 1),
                            "ref": _fr(100 * float(r["reference"]), 1),
                            "gagne": float(r["exactitude_test"]) > float(r["reference"])} for r in imp]
    return d
