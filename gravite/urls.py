from django.urls import path

from . import views

app_name = "gravite"

urlpatterns = [
    path("", views.page, name="page"),
]
