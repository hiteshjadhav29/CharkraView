from django.urls import path
from . import views

app_name = "satellite"

urlpatterns = [
    path("", views.satellite_index, name="index"),
    path("api/layers/", views.layers_api, name="api_layers"),
]
