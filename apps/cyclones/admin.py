from django.contrib import admin
from .models import Cyclone, CycloneTrackPoint


class CycloneTrackPointInline(admin.TabularInline):
    model = CycloneTrackPoint
    extra = 0
    fields = ("observed_at", "latitude", "longitude", "wind_kt", "pressure_hpa", "classification")
    readonly_fields = fields
    max_num = 20


@admin.register(Cyclone)
class CycloneAdmin(admin.ModelAdmin):
    list_display = ("name", "basin", "season", "status", "max_wind_kt", "min_pressure_hpa", "source_name", "is_active_live")
    list_filter = ("basin", "season", "status", "is_active_live", "source_name")
    search_fields = ("name", "external_id")
    inlines = [CycloneTrackPointInline]


@admin.register(CycloneTrackPoint)
class CycloneTrackPointAdmin(admin.ModelAdmin):
    list_display = ("cyclone", "observed_at", "latitude", "longitude", "wind_kt", "pressure_hpa", "source_name")
    list_filter = ("source_name",)
    search_fields = ("cyclone__name",)
