from django.shortcuts import render

from . import services


def page(request):
    d = services.donnees()
    graph = {k: d[k] for k in ("choix_k", "acp", "age_sexe", "annees", "roc") if d.get(k)}
    if d.get("xgb"):
        graph["deciles"] = d["xgb"]["deciles"]
    return render(request, "conducteurs/page.html", {"d": d, "graph": graph, "page": "conducteurs"})
