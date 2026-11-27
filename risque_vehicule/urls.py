from django.urls import path

from . import views

app_name = "risque_vehicule"

urlpatterns = [
    path("", views.tableau_de_bord, name="dashboard"),
    path("prediction/", views.prediction, name="prediction"),
    path("api/prediction/", views.api_prediction, name="api_prediction"),
]
