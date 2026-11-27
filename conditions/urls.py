from django.urls import path

from . import views

app_name = "conditions"

urlpatterns = [
    path("", views.page, name="page"),
    path("api/", views.api, name="api"),
]
