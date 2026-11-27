from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from . import services


def page(request):
    d, graph = services.donnees()
    victime, contexte, pieton = services.champs()
    graph = dict(graph, scenarios=[{"nom": n, "valeurs": {k: str(v) for k, v in s.items()}}
                                   for n, s in services.SCENARIOS])
    return render(request, "pietons/page.html", {
        "d": d, "graph": graph, "victime": victime, "contexte": contexte, "pieton": pieton,
        "vars31": services.VARS_31, "vars32": services.VARS_32, "scenarios": services.SCENARIOS,
        "page": "pietons"})


@require_POST
def api(request):
    return JsonResponse(services.simuler(request.POST))
