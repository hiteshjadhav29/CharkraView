"""Models for official and model-based cyclone forecasts."""

from django.db import models
from apps.cyclones.models import Cyclone


class Forecast(models.Model):
    cyclone = models.ForeignKey(
        Cyclone,
        on_delete=models.CASCADE,
        related_name="forecasts",
    )
    source_name = models.CharField(max_length=100)
    model_name = models.CharField(max_length=120, default="Official Advisory")
    issued_at = models.DateTimeField(db_index=True)
    advisory_number = models.CharField(max_length=40, blank=True)
    is_experimental = models.BooleanField(default=False)
    summary = models.TextField(blank=True)
    source_url = models.URLField(max_length=500, blank=True)
    cone_geojson = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cyclone", "source_name", "model_name", "issued_at"],
                name="uniq_cyclone_forecast",
            )
        ]

    def __str__(self) -> str:
        return f"{self.cyclone.name} - {self.model_name} ({self.issued_at:%Y-%m-%d %H:%M})"


class ForecastPoint(models.Model):
    forecast = models.ForeignKey(
        Forecast,
        on_delete=models.CASCADE,
        related_name="points",
    )
    lead_hours = models.IntegerField()
    valid_at = models.DateTimeField()
    latitude = models.FloatField()
    longitude = models.FloatField()
    wind_kt = models.FloatField(null=True, blank=True)
    pressure_hpa = models.FloatField(null=True, blank=True)
    category = models.CharField(max_length=32, blank=True)
    uncertainty_radius_km = models.FloatField(default=0.0)

    class Meta:
        ordering = ["lead_hours"]
        constraints = [
            models.UniqueConstraint(
                fields=["forecast", "lead_hours"],
                name="uniq_forecast_lead_hours",
            )
        ]

    def __str__(self) -> str:
        return f"+{self.lead_hours}h ({self.latitude:.2f}, {self.longitude:.2f})"
