from django.shortcuts import render

# Chaque axe de l'équipe : ajoute une ligne ici quand une nouvelle app est intégrée.
AXES = [
    {"code": "A1", "titre": "Gravité et prévisions",
     "texte": "Prédire la gravité d'un accident dès sa déclaration, et le nombre d'accidents de chaque gravité en 2026.",
     "liens": [("gravite:page", "Les résultats")]},
    {"code": "A2", "titre": "Conditions routières",
     "texte": "Les combinaisons de route, de météo, d'éclairage et de chaussée qui rendent un accident plus grave, et le niveau de risque d'un tronçon.",
     "liens": [("conditions:page", "L'analyse et le simulateur")]},
    {"code": "A3", "titre": "Piétons et usagers vulnérables",
     "texte": "Quand la victime est un piéton plutôt qu'un conducteur, et les huit profils de piétons blessés à protéger en priorité.",
     "liens": [("pietons:page", "L'analyse et le simulateur")]},
    {"code": "A4", "titre": "Conducteurs à risque",
     "texte": "Les manœuvres qui finissent en dérapage ou en sortie de route, et les profils de conducteurs à cibler.",
     "liens": [("conducteurs:page", "Les profils")]},
    # Numéro provisoire : remplacer "A5" par le vrai numéro de l'axe si besoin.
    {"code": "A5", "titre": "Facteurs de risque véhicule et conducteur",
     "texte": "Ce qui fait basculer un accident du léger au mortel, et un simulateur XGBoost en direct.",
     "liens": [("risque_vehicule:dashboard", "Les données"), ("risque_vehicule:prediction", "Le simulateur")]},
    {"code": "A6", "titre": "Hotspots et patrouilles",
     "texte": "Où et quand se concentrent les accidents graves, et où placer les patrouilles.",
     "liens": [("hotspots:page", "La carte")]},
    {"code": "A7", "titre": "Présence policière",
     "texte": "Profils des collisions selon l'heure et la météo, et sept modèles pour prédire si la police viendra.",
     "liens": [("police:page", "L'analyse et le simulateur")]},
]


def accueil(request):
    return render(request, "accueil.html", {"axes": AXES, "page": "accueil"})
