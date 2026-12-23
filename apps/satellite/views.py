"""Views and API endpoints for real-time satellite imagery."""

import json
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services import get_satellite_viewer_context


def satellite_index(request):
    basin = request.GET.get("basin", "NI").strip().upper()
    date_str = request.GET.get("date", "").strip() or None
    ctx = get_satellite_viewer_context(basin_code=basin, selected_date=date_str)
    ctx["layers_json"] = json.dumps(
        [
            {
                "id": layer.layer_id,
                "title": layer.title,
                "category": layer.category,
                "url": layer.get_resolved_tile_url(
                    date_str if (date_str and layer.latest_date and date_str <= layer.latest_date) else None
                ),
                "max_zoom": layer.max_zoom,
                "min_zoom": layer.min_zoom,
                "is_overlay": layer.is_overlay,
                "opacity": layer.default_opacity,
                "date": date_str if (date_str and layer.latest_date and date_str <= layer.latest_date) else layer.latest_date,
                "attribution": layer.attribution,
            }
            for layer in ctx["layers"]
        ]
    )
    ctx["cyclones_json"] = json.dumps(
        [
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
                "track": [],
                "forecast": [],
                "cone": {},
            }
            for c in ctx["map_cyclones"]
        ]
    )
    ctx["bbox_json"] = json.dumps(list(ctx["selected_bbox"]))
    ctx["active_page"] = "satellite"
    return render(request, "satellite/index.html", ctx)


@api_view(["GET"])
def layers_api(request):
    basin = request.GET.get("basin", "NI").strip().upper()
    date_str = request.GET.get("date", "").strip() or None
    ctx = get_satellite_viewer_context(basin_code=basin, selected_date=date_str)
    return Response(
        {
            "basin": ctx["selected_basin"],
            "date": ctx["selected_date"],
            "layers": ctx["snapshots"],
        }
    )
