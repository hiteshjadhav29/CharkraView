"""Service helpers for the main ChakraView dashboard."""

from __future__ import annotations

from django.db.models import Avg, Count, Max
from apps.cyclones.models import Cyclone
from apps.data_sources.models import Bulletin, DataSource, SatelliteLayer, SyncLog
from apps.forecasts.models import Forecast


def global_context(request) -> dict:
    """Global template context processor for sidebar badges and status bar."""
    try:
        active_count = Cyclone.objects.filter(is_active_live=True).count()
        total_cyclones = Cyclone.objects.count()
        healthy_sources = DataSource.objects.filter(status__in=["ok", "partial"]).count()
        total_sources = DataSource.objects.count()
    except Exception:
        active_count = total_cyclones = healthy_sources = total_sources = 0

    return {
        "nav_active_count": active_count,
        "nav_total_cyclones": total_cyclones,
        "nav_healthy_sources": healthy_sources,
        "nav_total_sources": total_sources,
    }


def get_dashboard_overview() -> dict:
    """Aggregate KPIs, recent cyclones, active storms, forecasts, layers, and bulletins."""
    active_storms = list(Cyclone.objects.filter(is_active_live=True)[:6])
    recent_cyclones = list(
        Cyclone.objects.prefetch_related("track_points").order_by(
            "-is_active_live", "-last_observed_at", "-season"
        )[:8]
    )
    strongest_storm = (
        Cyclone.objects.filter(max_wind_kt__isnull=False).order_by("-max_wind_kt").first()
    )
    stats = Cyclone.objects.aggregate(
        total=Count("id"),
        avg_wind=Avg("max_wind_kt"),
        max_wind=Max("max_wind_kt"),
    )

    basin_rows = list(
        Cyclone.objects.values("basin")
        .annotate(count=Count("id"), peak_wind=Max("max_wind_kt"))
        .order_by("-count")
    )
    season_rows = list(
        Cyclone.objects.values("season")
        .annotate(count=Count("id"), peak_wind=Max("max_wind_kt"))
        .order_by("season")
    )

    layers = list(SatelliteLayer.objects.filter(is_active=True)[:6])
    bulletins = list(Bulletin.objects.select_related("source").all()[:6])
    sources = list(DataSource.objects.all())
    recent_forecasts = list(
        Forecast.objects.select_related("cyclone").prefetch_related("points").all()[:5]
    )
    last_sync = SyncLog.objects.first()

    # Build map feature payload (active + most recent 6 historical tracks for rich initial map)
    map_cyclones = active_storms if active_storms else recent_cyclones[:6]
    map_payload = []
    for c in map_cyclones:
        pts = [
            {
                "lat": p.latitude,
                "lon": p.longitude,
                "wind_kt": p.wind_kt,
                "pressure_hpa": p.pressure_hpa,
                "time": p.observed_at.isoformat(),
                "cls": p.classification,
            }
            for p in c.track_points.all().order_by("observed_at")
        ]
        fc = c.forecasts.prefetch_related("points").first()
        fc_pts = []
        cone = {}
        if fc:
            cone = fc.cone_geojson or {}
            fc_pts = [
                {
                    "lead_hours": fp.lead_hours,
                    "lat": fp.latitude,
                    "lon": fp.longitude,
                    "wind_kt": fp.wind_kt,
                    "pressure_hpa": fp.pressure_hpa,
                    "radius_km": fp.uncertainty_radius_km,
                    "valid_at": fp.valid_at.isoformat(),
                }
                for fp in fc.points.all()
            ]
        map_payload.append(
            {
                "id": c.id,
                "name": c.name,
                "basin": c.basin,
                "season": c.season,
                "status": c.status,
                "is_live": c.is_active_live,
                "category": c.imd_category,
                "category_code": c.category_code,
                "max_wind_kt": c.max_wind_kt,
                "min_pressure_hpa": c.min_pressure_hpa,
                "color": c.severity_color,
                "current_lat": c.current_lat,
                "current_lon": c.current_lon,
                "track": pts,
                "forecast": fc_pts,
                "cone": cone,
            }
        )

    return {
        "active_storms": active_storms,
        "active_count": len(active_storms),
        "total_cyclones": stats["total"] or 0,
        "avg_wind_kt": round(stats["avg_wind"] or 0, 1),
        "peak_wind_kt": round(stats["max_wind"] or 0, 1),
        "strongest_storm": strongest_storm,
        "forecast_count": Forecast.objects.count(),
        "layer_count": SatelliteLayer.objects.filter(is_active=True).count(),
        "bulletin_count": Bulletin.objects.count(),
        "recent_cyclones": recent_cyclones,
        "layers": layers,
        "bulletins": bulletins,
        "sources": sources,
        "recent_forecasts": recent_forecasts,
        "last_sync": last_sync,
        "basin_rows": basin_rows,
        "season_rows": season_rows,
        "map_payload": map_payload,
    }
