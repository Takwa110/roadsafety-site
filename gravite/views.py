from django.shortcuts import render

from . import services


def page(request):
    d = services.donnees()
    xgb = next((m for m in d["modeles"] if m["nom"] == "XGBoost"), d["modeles"][-1])
    graph = {"modeles": d["graph_modeles"], "series": d["series"]}
    return render(request, "gravite/page.html", {"d": d, "xgb": xgb, "graph": graph, "page": "gravite"})
