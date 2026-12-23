"""Models for external satellite and cyclone data sources."""

from django.db import models


class DataSource(models.Model):
    SOURCE_TYPES = [
        ("satellite", "Satellite Imagery"),
        ("cyclone_live", "Live Cyclone Feed"),
        ("cyclone_history", "Historical Cyclone Archive"),
        ("bulletin", "Weather Bulletin / CAP"),
    ]
    STATUS_CHOICES = [
        ("idle", "Idle"),
        ("ok", "Healthy"),
        ("partial", "Partial"),
        ("error", "Error"),
    ]

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=60, unique=True)
    source_type = models.CharField(max_length=32, choices=SOURCE_TYPES)
    base_url = models.URLField(max_length=500)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="idle")
    last_synced_at = models.DateTimeField(null=True, blank=True)
    last_message = models.TextField(blank=True)
    records_synced = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_source_type_display()})"


class SatelliteLayer(models.Model):
    CATEGORIES = [
        ("visible", "True Color / Visible"),
        ("infrared", "Infrared / Cloud Top"),
        ("precipitation", "Precipitation"),
        ("sst", "Sea Surface Temp"),
        ("atmosphere", "Atmosphere / Aerosol"),
    ]

    source = models.ForeignKey(
        DataSource,
        on_delete=models.CASCADE,
        related_name="satellite_layers",
    )
    layer_id = models.CharField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=32, choices=CATEGORIES, default="visible")
    tile_matrix_set = models.CharField(
        max_length=80, default="GoogleMapsCompatible_Level9"
    )
    image_format = models.CharField(max_length=16, default="jpg")
    min_zoom = models.PositiveSmallIntegerField(default=1)
    max_zoom = models.PositiveSmallIntegerField(default=9)
    latest_date = models.CharField(max_length=40, blank=True)
    supports_subdaily = models.BooleanField(default=False)
    is_overlay = models.BooleanField(default=False)
    default_opacity = models.FloatField(default=1.0)
    wmts_url_template = models.CharField(max_length=500)
    attribution = models.CharField(max_length=300, blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=10)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "title"]

    def __str__(self) -> str:
        return self.title

    def get_resolved_tile_url(self, date_str: str | None = None) -> str:
        target_date = date_str or self.latest_date or "default"
        return self.wmts_url_template.replace("{time}", target_date)


class SyncLog(models.Model):
    STATUS_CHOICES = [
        ("success", "Success"),
        ("partial", "Partial"),
        ("failed", "Failed"),
    ]

    source = models.ForeignKey(
        DataSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sync_logs",
    )
    command_name = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="success")
    records_processed = models.IntegerField(default=0)
    message = models.TextField(blank=True)
    duration_ms = models.IntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"[{self.status}] {self.command_name} @ {self.started_at:%Y-%m-%d %H:%M}"


class Bulletin(models.Model):
    SEVERITIES = [
        ("info", "Info"),
        ("advisory", "Advisory"),
        ("watch", "Watch"),
        ("warning", "Warning"),
        ("extreme", "Extreme"),
    ]

    source = models.ForeignKey(
        DataSource,
        on_delete=models.CASCADE,
        related_name="bulletins",
    )
    external_id = models.CharField(max_length=255, unique=True)
    title = models.CharField(max_length=300)
    basin = models.CharField(max_length=16, blank=True)
    summary = models.TextField(blank=True)
    raw_text = models.TextField(blank=True)
    url = models.URLField(max_length=600, blank=True)
    severity = models.CharField(max_length=16, choices=SEVERITIES, default="info")
    published_at = models.DateTimeField(null=True, blank=True)
    parsed_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self) -> str:
        return self.title
