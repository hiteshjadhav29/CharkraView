"""Views and API endpoints for cyclone forecasts."""

import json
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.cyclones.services import get_satellite_layers_payload
from .services import get_forecasts_payload


def forecast_list(request):
    filter_type = request.GET.get("type", "").strip()
    forecasts, payload = get_forecasts_payload(experimental_filter=filter_type)
    return render(
        request,
        "forecasts/index.html",
        {
            "forecasts": forecasts,
            "selected_type": filter_type,
            "forecasts_json": json.dumps(payload),
            "layers_json": json.dumps(get_satellite_layers_payload()),
            "active_page": "forecasts",
        },
    )


@api_view(["GET"])
def forecast_list_api(request):
    filter_type = request.GET.get("type", "").strip()
    _forecasts, payload = get_forecasts_payload(experimental_filter=filter_type)
    return Response({"count": len(payload), "results": payload})
