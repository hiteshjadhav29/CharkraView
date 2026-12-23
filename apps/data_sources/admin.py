from django.contrib import admin
from .models import Bulletin, DataSource, SatelliteLayer, SyncLog


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ("name", "source_type", "status", "records_synced", "last_synced_at", "is_active")
    list_filter = ("source_type", "status", "is_active")
    search_fields = ("name", "slug", "base_url")


@admin.register(SatelliteLayer)
class SatelliteLayerAdmin(admin.ModelAdmin):
    list_display = ("title", "layer_id", "category", "latest_date", "is_overlay", "is_active")
    list_filter = ("category", "is_overlay", "is_active")
    search_fields = ("title", "layer_id")


@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ("command_name", "source", "status", "records_processed", "duration_ms", "started_at")
    list_filter = ("status", "command_name")


@admin.register(Bulletin)
class BulletinAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "basin", "severity", "published_at")
    list_filter = ("severity", "basin", "source")
    search_fields = ("title", "summary")
