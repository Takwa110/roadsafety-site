from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.accueil, name="accueil"),
    path("gravite/", include("gravite.urls")),
    path("conditions/", include("conditions.urls")),
    path("pietons/", include("pietons.urls")),
    path("risque/", include("risque_vehicule.urls")),
    path("conducteurs/", include("conducteurs.urls")),
    path("hotspots/", include("hotspots.urls")),
    path("police/", include("police.urls")),
]
