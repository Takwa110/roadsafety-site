from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from . import services

LIBELLES = {"police_force": "Force de police", "area": "Zone", "speed_limit": "Limitation de vitesse",
            "light": "Luminosité", "weather": "Météo", "road_surface": "Chaussée", "road_type_cat": "Type de route",
            "junction_detail_cat": "Intersection", "first_road_class_cat": "Classe de route",
            "day_of_week": "Jour", "season": "Saison"}


def page(request):
    d = services.donnees()
    blocs = [("Nombre de victimes", d["victimes"]), ("Nombre de véhicules", d["vehicules"]),
             ("Limitation de vitesse", d["vitesse"]), ("Luminosité", d["lumiere"]),
             ("Météo", d["meteo"]), ("État de la chaussée", d["surface"])]
    champs = [{"nom": n, "libelle": LIBELLES[n], "type": "select", "choix": services.CHOIX[n],
               "defaut": services.DEFAUTS[n]} for n in LIBELLES]
    champs += [{"nom": "hour", "libelle": "Heure", "type": "range", "min": 0, "max": 23, "defaut": 14},
               {"nom": "vehicles", "libelle": "Véhicules impliqués", "type": "range", "min": 1, "max": 6, "defaut": 2},
               {"nom": "casualties", "libelle": "Victimes", "type": "range", "min": 1, "max": 6, "defaut": 1}]
    graph = {k: d[k] for k in ("points", "grille", "heure", "choix_k", "acp", "modeles_graph") if k in d}
    regression = next((m for m in d["modeles"] if m["nom"].startswith("Régression")), d["modeles"][-1])
    taux_num = d["taux_global"].replace(",", ".")
    return render(request, "police/page.html", {"d": d, "blocs": blocs, "champs": champs, "graph": graph,
                                                "regression": regression, "taux_global_num": taux_num,
                                                "page": "police"})


@require_POST
def api(request):
    return JsonResponse(services.simuler(request.POST))
