from django.contrib import admin
from .models import Forecast, ForecastPoint


class ForecastPointInline(admin.TabularInline):
    model = ForecastPoint
    extra = 0


@admin.register(Forecast)
class ForecastAdmin(admin.ModelAdmin):
    list_display = ("cyclone", "source_name", "model_name", "issued_at", "is_experimental")
    list_filter = ("source_name", "is_experimental")
    search_fields = ("cyclone__name", "model_name")
    inlines = [ForecastPointInline]
