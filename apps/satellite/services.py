"""Satellite imagery viewer services backed by real NASA EOSDIS GIBS."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from apps.cyclones.models import Cyclone
from apps.data_sources.models import SatelliteLayer
from apps.data_sources.providers.nasa_gibs import BASIN_BBOXES, NasaGibsProvider


def get_satellite_viewer_context(basin_code: str = "NI", selected_date: str | None = None) -> dict:
    provider = NasaGibsProvider()
    layers = list(SatelliteLayer.objects.filter(is_active=True))
    if basin_code not in BASIN_BBOXES:
        basin_code = "NI"
    basin_info = BASIN_BBOXES[basin_code]

    fallback_date = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    chosen_date = selected_date or (layers[0].latest_date if layers and layers[0].latest_date else fallback_date)

    snapshots = []
    for layer in layers:
        img_fmt = "image/png" if layer.image_format == "png" else "image/jpeg"
        if selected_date and layer.latest_date and selected_date <= layer.latest_date:
            snap_date = selected_date
        else:
            snap_date = layer.latest_date or selected_date or fallback_date
        snapshots.append(
            {
                "layer_id": layer.layer_id,
                "title": layer.title,
                "description": layer.description,
                "category": layer.category,
                "date": snap_date,
                "is_overlay": layer.is_overlay,
                "snapshot_url": provider.build_snapshot_url(
                    layer_id=layer.layer_id,
                    bbox=basin_info["bbox"],
                    target_date=snap_date,
                    width=960,
                    height=540,
                    image_format=img_fmt,
                ),
                "tile_url": layer.get_resolved_tile_url(snap_date),
            }
        )

    map_cyclones = list(
        Cyclone.objects.filter(current_lat__isnull=False, current_lon__isnull=False)
        .order_by("-is_active_live", "-last_observed_at")[:10]
    )

    return {
        "layers": layers,
        "snapshots": snapshots,
        "basins": [{"code": k, "label": v["label"], "bbox": v["bbox"]} for k, v in BASIN_BBOXES.items()],
        "selected_basin": basin_code,
        "selected_basin_label": basin_info["label"],
        "selected_bbox": basin_info["bbox"],
        "selected_date": chosen_date,
        "map_cyclones": map_cyclones,
    }
