from django.shortcuts import render

from . import services


def page(request):
    d = services.donnees()
    carte = {k: d[k] for k in ("hotspots", "patrouilles") if k in d}
    return render(request, "hotspots/page.html", {"d": d, "carte": carte, "page": "hotspots"})
