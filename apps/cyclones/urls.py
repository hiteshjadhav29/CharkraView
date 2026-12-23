from django.urls import path
from . import views

app_name = "cyclones"

urlpatterns = [
    path("", views.cyclone_list, name="list"),
    path("<int:pk>/", views.cyclone_detail, name="detail"),
    path("api/", views.cyclone_list_api, name="api_list"),
    path("api/<int:pk>/", views.cyclone_detail_api, name="api_detail"),
]
