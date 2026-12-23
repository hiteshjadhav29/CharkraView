from django.urls import path
from . import views

app_name = "data_sources"

urlpatterns = [
    path("", views.sources_index, name="index"),
    path("sync/", views.trigger_sync, name="trigger_sync"),
    path("api/", views.sources_api, name="api_list"),
]
