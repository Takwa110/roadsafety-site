from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from . import services
from .forms import PredictionForm


def tableau_de_bord(request):
    try:
        d = services.donnees_dashboard()
        erreur = None
    except FileNotFoundError as e:
        d, erreur = {}, str(e)
    graphiques = {k: d[k] for k in ("heure", "comparaison", "acp_variance") if k in d}

    # Chapitres affichés (numérotés dans l'ordre de l'itinéraire)
    possibles = [("lieu", "Le lieu", "zone"), ("vitesse", "La vitesse", "vitesse"),
                 ("moment", "Le moment", ("heure", "lumiere", "meteo")),
                 ("vehicule", "Le véhicule", "vehicule"), ("conducteur", "Le conducteur", "age"),
                 ("profils", "Les profils", "profil"), ("modele", "Le modèle", None)]
    chapitres, num = [], {}
    for cid, titre, cle in possibles:
        cles = cle if isinstance(cle, tuple) else (cle,)
        if cle is None or any(d.get(k) for k in cles):
            num[cid] = len(chapitres) + 1
            chapitres.append({"id": cid, "titre": titre, "num": num[cid]})

    return render(request, "risque_vehicule/dashboard.html",
                  {"d": d, "graphiques": graphiques, "erreur": erreur, "page": "dashboard",
                   "chapitres": chapitres, "num": num})


def prediction(request):
    form = PredictionForm(request.POST or None)
    resultat = None
    if request.method == "POST" and form.is_valid():
        resultat = services.simuler(form.entree_modele())
    return render(request, "risque_vehicule/prediction.html", {
        "form": form, "resultat": resultat, "page": "prediction",
    })


@require_POST
def api_prediction(request):
    form = PredictionForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"erreurs": form.errors}, status=400)
    return JsonResponse(services.simuler(form.entree_modele()))
