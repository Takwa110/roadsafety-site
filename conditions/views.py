from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from . import services


def page(request):
    d = services.donnees()
    graph = {k: d[k] for k in ("grille", "vitesse_graph", "acp") if k in d}
    graph["scenarios"] = [{"nom": n, "valeurs": {k: str(v) for k, v in s.items()}} for n, s in services.SCENARIOS]
    return render(request, "conditions/page.html", {"d": d, "graph": graph, "champs": services.choix(),
                                                    "scenarios": services.SCENARIOS, "page": "conditions"})


@require_POST
def api(request):
    return JsonResponse(services.simuler(request.POST))
