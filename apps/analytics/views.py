"""Views and JSON APIs for historical cyclone analytics."""

import json
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services import get_analytics_summary


def analytics_index(request):
    ctx = get_analytics_summary()
    ctx["by_season_json"] = json.dumps(ctx["by_season"])
    ctx["by_basin_json"] = json.dumps(ctx["by_basin"])
    ctx["by_category_json"] = json.dumps(ctx["by_category"])
    ctx["scatter_json"] = json.dumps(ctx["pressure_wind_pairs"])
    ctx["active_page"] = "analytics"
    return render(request, "analytics/index.html", ctx)


@api_view(["GET"])
def analytics_api(request):
    ctx = get_analytics_summary()
    return Response(
        {
            "total_storms": ctx["total_storms"],
            "total_points": ctx["total_points"],
            "avg_wind_kt": ctx["avg_wind_kt"],
            "max_wind_kt": ctx["max_wind_kt"],
            "min_pressure_hpa": ctx["min_pressure_hpa"],
            "by_season": ctx["by_season"],
            "by_basin": ctx["by_basin"],
            "by_category": ctx["by_category"],
            "pressure_wind_pairs": ctx["pressure_wind_pairs"],
        }
    )
