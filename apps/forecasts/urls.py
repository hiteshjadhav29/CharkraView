from django.urls import path
from . import views

app_name = "forecasts"

urlpatterns = [
    path("", views.forecast_list, name="index"),
    path("api/", views.forecast_list_api, name="api_list"),
]
