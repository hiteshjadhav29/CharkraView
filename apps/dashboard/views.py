"""Views for the ChakraView primary dashboard."""

import json
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services import get_dashboard_overview


def index(request):
    ctx = get_dashboard_overview()
    ctx["map_payload_json"] = json.dumps(ctx["map_payload"])
    ctx["layers_json"] = json.dumps(
        [
            {
                "id": layer.layer_id,
                "title": layer.title,
                "category": layer.category,
                "url": layer.get_resolved_tile_url(),
                "max_zoom": layer.max_zoom,
                "min_zoom": layer.min_zoom,
                "is_overlay": layer.is_overlay,
                "opacity": layer.default_opacity,
                "date": layer.latest_date,
                "attribution": layer.attribution,
            }
            for layer in ctx["layers"]
        ]
    )
    ctx["basin_chart_json"] = json.dumps(ctx["basin_rows"])
    ctx["season_chart_json"] = json.dumps(ctx["season_rows"])
    ctx["active_page"] = "dashboard"
    return render(request, "dashboard/index.html", ctx)


@api_view(["GET"])
def overview_api(request):
    ctx = get_dashboard_overview()
    return Response(
        {
            "active_count": ctx["active_count"],
            "total_cyclones": ctx["total_cyclones"],
            "peak_wind_kt": ctx["peak_wind_kt"],
            "avg_wind_kt": ctx["avg_wind_kt"],
            "forecast_count": ctx["forecast_count"],
            "layer_count": ctx["layer_count"],
            "bulletin_count": ctx["bulletin_count"],
            "map_cyclones": ctx["map_payload"],
            "basins": ctx["basin_rows"],
            "seasons": ctx["season_rows"],
        }
    )
