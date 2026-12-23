"""Services for forecast visualization and trajectory comparison."""

from __future__ import annotations

from .models import Forecast


def get_forecasts_payload(experimental_filter: str = "") -> tuple[list[Forecast], list[dict]]:
    qs = Forecast.objects.select_related("cyclone").prefetch_related("points", "cyclone__track_points")
    if experimental_filter == "official":
        qs = qs.filter(is_experimental=False)
    elif experimental_filter == "experimental":
        qs = qs.filter(is_experimental=True)

    forecasts = list(qs[:25])
    payload = []
    for fc in forecasts:
        c = fc.cyclone
        payload.append(
            {
                "id": fc.id,
                "cyclone_id": c.id,
                "name": c.name,
                "basin": c.basin,
                "season": c.season,
                "model_name": fc.model_name,
                "source_name": fc.source_name,
                "is_experimental": fc.is_experimental,
                "issued_at": fc.issued_at.isoformat(),
                "color": c.severity_color,
                "track": [
                    {
                        "lat": p.latitude,
                        "lon": p.longitude,
                        "wind_kt": p.wind_kt,
                        "time": p.observed_at.isoformat(),
                    }
                    for p in c.track_points.all().order_by("observed_at")
                ],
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
                "cone": fc.cone_geojson,
            }
        )
    return forecasts, payload
