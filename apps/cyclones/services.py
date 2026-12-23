"""Query and serialization helpers for cyclone records and tracks."""

from __future__ import annotations

from django.db.models import Q
from apps.data_sources.models import SatelliteLayer
from .models import Cyclone


def filter_cyclones(basin: str = "", season: str = "", status: str = "", query: str = ""):
    qs = Cyclone.objects.all()
    if basin:
        qs = qs.filter(basin=basin)
    if season and season.isdigit():
        qs = qs.filter(season=int(season))
    if status == "live":
        qs = qs.filter(is_active_live=True)
    elif status:
        qs = qs.filter(status=status)
    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(external_id__icontains=query)
            | Q(classification__icontains=query)
            | Q(source_name__icontains=query)
        )
    return qs


def serialize_cyclone_detail(cyclone: Cyclone) -> dict:
    track_points = [
        {
            "observed_at": p.observed_at.isoformat(),
            "lat": p.latitude,
            "lon": p.longitude,
            "wind_kt": p.wind_kt,
            "pressure_hpa": p.pressure_hpa,
            "classification": p.classification,
            "nature": p.storm_nature,
        }
        for p in cyclone.track_points.all().order_by("observed_at")
    ]
    forecasts = []
    for fc in cyclone.forecasts.prefetch_related("points").all():
        forecasts.append(
            {
                "id": fc.id,
                "source_name": fc.source_name,
                "model_name": fc.model_name,
                "issued_at": fc.issued_at.isoformat(),
                "is_experimental": fc.is_experimental,
                "summary": fc.summary,
                "cone": fc.cone_geojson,
                "points": [
                    {
                        "lead_hours": fp.lead_hours,
                        "valid_at": fp.valid_at.isoformat(),
                        "lat": fp.latitude,
                        "lon": fp.longitude,
                        "wind_kt": fp.wind_kt,
                        "pressure_hpa": fp.pressure_hpa,
                        "category": fp.category,
                        "radius_km": fp.uncertainty_radius_km,
                    }
                    for fp in fc.points.all()
                ],
            }
        )
    return {
        "id": cyclone.id,
        "external_id": cyclone.external_id,
        "name": cyclone.name,
        "basin": cyclone.basin,
        "basin_display": cyclone.get_basin_display(),
        "season": cyclone.season,
        "status": cyclone.status,
        "is_active_live": cyclone.is_active_live,
        "classification": cyclone.classification,
        "imd_category": cyclone.imd_category,
        "category_code": cyclone.category_code,
        "saffir_simpson": cyclone.saffir_simpson_label,
        "max_wind_kt": cyclone.max_wind_kt,
        "max_wind_kmh": cyclone.max_wind_kmh,
        "min_pressure_hpa": cyclone.min_pressure_hpa,
        "current_lat": cyclone.current_lat,
        "current_lon": cyclone.current_lon,
        "movement_dir": cyclone.movement_dir,
        "movement_speed_kt": cyclone.movement_speed_kt,
        "color": cyclone.severity_color,
        "source_name": cyclone.source_name,
        "source_url": cyclone.source_url,
        "started_at": cyclone.started_at.isoformat() if cyclone.started_at else None,
        "ended_at": cyclone.ended_at.isoformat() if cyclone.ended_at else None,
        "track": track_points,
        "forecasts": forecasts,
    }


def get_satellite_layers_payload() -> list[dict]:
    return [
        {
            "id": l.layer_id,
            "title": l.title,
            "category": l.category,
            "url": l.get_resolved_tile_url(),
            "max_zoom": l.max_zoom,
            "min_zoom": l.min_zoom,
            "is_overlay": l.is_overlay,
            "opacity": l.default_opacity,
            "date": l.latest_date,
            "attribution": l.attribution,
        }
        for l in SatelliteLayer.objects.filter(is_active=True)
    ]
