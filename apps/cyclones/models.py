"""Models for tropical cyclones and observed best-track positions."""

from django.db import models


class Cyclone(models.Model):
    BASIN_CHOICES = [
        ("NI", "North Indian Ocean"),
        ("AL", "North Atlantic"),
        ("EP", "Eastern Pacific"),
        ("CP", "Central Pacific"),
        ("WP", "Western Pacific"),
        ("SI", "South Indian Ocean"),
        ("SP", "South Pacific"),
        ("SA", "South Atlantic"),
        ("OT", "Other"),
    ]
    STATUS_CHOICES = [
        ("active", "Active"),
        ("disturbance", "Disturbance / Invest"),
        ("dissipated", "Dissipated"),
        ("historical", "Historical"),
    ]

    external_id = models.CharField(max_length=120, unique=True)
    name = models.CharField(max_length=120)
    basin = models.CharField(max_length=8, choices=BASIN_CHOICES, default="NI")
    subbasin = models.CharField(max_length=16, blank=True)
    season = models.IntegerField(db_index=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="historical")
    classification = models.CharField(max_length=32, blank=True)
    max_wind_kt = models.FloatField(null=True, blank=True)
    min_pressure_hpa = models.FloatField(null=True, blank=True)
    current_lat = models.FloatField(null=True, blank=True)
    current_lon = models.FloatField(null=True, blank=True)
    movement_dir = models.CharField(max_length=32, blank=True)
    movement_speed_kt = models.FloatField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    last_observed_at = models.DateTimeField(null=True, blank=True)
    source_name = models.CharField(max_length=80, default="NOAA IBTrACS")
    source_url = models.URLField(max_length=500, blank=True)
    is_active_live = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_active_live", "-last_observed_at", "-season", "name"]
        indexes = [
            models.Index(fields=["basin", "season"]),
            models.Index(fields=["status", "is_active_live"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.season}, {self.basin})"

    @property
    def imd_category(self) -> str:
        """Return IMD / Saffir-Simpson friendly label based on max sustained wind (kt)."""
        w = self.max_wind_kt
        if w is None:
            return self.classification or "Unknown"
        if w >= 120:
            return "Super Cyclonic Storm"
        if w >= 90:
            return "Extremely Severe Cyclonic Storm"
        if w >= 64:
            return "Very Severe Cyclonic Storm"
        if w >= 48:
            return "Severe Cyclonic Storm"
        if w >= 34:
            return "Cyclonic Storm"
        if w >= 28:
            return "Deep Depression"
        return "Depression"

    @property
    def category_code(self) -> str:
        w = self.max_wind_kt
        if w is None:
            return self.classification or "TD"
        if w >= 120:
            return "SuCS"
        if w >= 90:
            return "ESCS"
        if w >= 64:
            return "VSCS"
        if w >= 48:
            return "SCS"
        if w >= 34:
            return "CS"
        if w >= 28:
            return "DD"
        return "D"

    @property
    def saffir_simpson_label(self) -> str:
        w = self.max_wind_kt
        if w is None:
            return "Unknown"
        if w >= 137:
            return "Cat 5 Hurricane"
        if w >= 113:
            return "Cat 4 Hurricane"
        if w >= 96:
            return "Cat 3 Hurricane"
        if w >= 83:
            return "Cat 2 Hurricane"
        if w >= 64:
            return "Cat 1 Hurricane"
        if w >= 34:
            return "Tropical Storm"
        return "Tropical Depression"

    @property
    def max_wind_kmh(self) -> float | None:
        if self.max_wind_kt is None:
            return None
        return round(self.max_wind_kt * 1.852, 1)

    @property
    def severity_color(self) -> str:
        w = self.max_wind_kt or 0
        if w >= 120:
            return "#ff2e63"
        if w >= 90:
            return "#ff5e3a"
        if w >= 64:
            return "#ff9f1c"
        if w >= 48:
            return "#facc15"
        if w >= 34:
            return "#38bdf8"
        return "#64748b"


class CycloneTrackPoint(models.Model):
    cyclone = models.ForeignKey(
        Cyclone,
        on_delete=models.CASCADE,
        related_name="track_points",
    )
    observed_at = models.DateTimeField(db_index=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    wind_kt = models.FloatField(null=True, blank=True)
    pressure_hpa = models.FloatField(null=True, blank=True)
    classification = models.CharField(max_length=32, blank=True)
    storm_nature = models.CharField(max_length=16, blank=True)
    source_name = models.CharField(max_length=80, default="NOAA IBTrACS")
    raw_metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["observed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cyclone", "observed_at", "source_name"],
                name="uniq_cyclone_trackpoint",
            )
        ]

    def __str__(self) -> str:
        return f"{self.cyclone.name} @ {self.observed_at:%Y-%m-%d %H:%M} ({self.latitude:.2f}, {self.longitude:.2f})"
