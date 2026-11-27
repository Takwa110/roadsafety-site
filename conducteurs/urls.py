from django.urls import path

from . import views

app_name = "conducteurs"

urlpatterns = [
    path("", views.page, name="page"),
]
