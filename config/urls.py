"""Root URL configuration for ChakraView."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.dashboard.urls")),
    path("cyclones/", include("apps.cyclones.urls")),
    path("forecasts/", include("apps.forecasts.urls")),
    path("satellite/", include("apps.satellite.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("data-sources/", include("apps.data_sources.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
