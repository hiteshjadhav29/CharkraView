"""Views and JSON API endpoints for cyclones."""

import json
from django.shortcuts import get_object_or_404, render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Cyclone
from .services import filter_cyclones, get_satellite_layers_payload, serialize_cyclone_detail


def cyclone_list(request):
    basin = request.GET.get("basin", "").strip()
    season = request.GET.get("season", "").strip()
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    cyclones = filter_cyclones(basin=basin, season=season, status=status, query=q)
    seasons = (
        Cyclone.objects.order_by("-season").values_list("season", flat=True).distinct()
    )
    return render(
        request,
        "cyclones/list.html",
        {
            "cyclones": cyclones,
            "seasons": seasons,
            "basins": Cyclone.BASIN_CHOICES,
            "selected_basin": basin,
            "selected_season": season,
            "selected_status": status,
            "search_query": q,
            "active_page": "cyclones",
        },
    )


def cyclone_detail(request, pk: int):
    cyclone = get_object_or_404(
        Cyclone.objects.prefetch_related("track_points", "forecasts__points"),
        pk=pk,
    )
    detail = serialize_cyclone_detail(cyclone)
    track_points = cyclone.track_points.all().order_by("-observed_at")
    return render(
        request,
        "cyclones/detail.html",
        {
            "cyclone": cyclone,
            "track_points": track_points,
            "detail_json": json.dumps(detail),
            "layers_json": json.dumps(get_satellite_layers_payload()),
            "active_page": "cyclones",
        },
    )


@api_view(["GET"])
def cyclone_list_api(request):
    qs = filter_cyclones(
        basin=request.GET.get("basin", "").strip(),
        season=request.GET.get("season", "").strip(),
        status=request.GET.get("status", "").strip(),
        query=request.GET.get("q", "").strip(),
    )[:100]
    data = [
        {
            "id": c.id,
            "external_id": c.external_id,
            "name": c.name,
            "basin": c.basin,
            "season": c.season,
            "status": c.status,
            "is_active_live": c.is_active_live,
            "category": c.imd_category,
            "category_code": c.category_code,
            "max_wind_kt": c.max_wind_kt,
            "min_pressure_hpa": c.min_pressure_hpa,
            "current_lat": c.current_lat,
            "current_lon": c.current_lon,
            "color": c.severity_color,
            "source_name": c.source_name,
        }
        for c in qs
    ]
    return Response({"count": len(data), "results": data})


@api_view(["GET"])
def cyclone_detail_api(request, pk: int):
    cyclone = get_object_or_404(
        Cyclone.objects.prefetch_related("track_points", "forecasts__points"),
        pk=pk,
    )
    return Response(serialize_cyclone_detail(cyclone))
