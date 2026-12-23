"""Orchestration services for registering and syncing external data sources."""

from __future__ import annotations

import logging
import math
import time
from datetime import datetime, timedelta, timezone

from django.conf import settings
from django.db import transaction
from django.utils import timezone as dj_timezone

from apps.cyclones.models import Cyclone, CycloneTrackPoint
from apps.forecasts.models import Forecast, ForecastPoint
from .models import Bulletin, DataSource, SatelliteLayer, SyncLog
from .providers.ibtracs_provider import IbtracsProvider
from .providers.imd_provider import ImdProvider
from .providers.nasa_gibs import NasaGibsProvider
from .providers.noaa_provider import NoaaNhcProvider

logger = logging.getLogger("chakraview.sync")


DEFAULT_SOURCES = [
    {
        "slug": "nasa-gibs",
        "name": "NASA EOSDIS GIBS",
        "source_type": "satellite",
        "base_url": settings.DATA_SOURCES["NASA_GIBS_WMTS_URL"],
        "description": "Near real-time global satellite tiles (VIIRS, MODIS, Himawari-9 IR, GOES-East GeoColor, GPM IMERG rainfall, GHRSST sea surface temperature).",
    },
    {
        "slug": "noaa-nhc",
        "name": "NOAA NHC Live Feed",
        "source_type": "cyclone_live",
        "base_url": settings.DATA_SOURCES["NOAA_NHC_CURRENT_STORMS_URL"],
        "description": "Official NOAA National Hurricane Center active tropical cyclone JSON feed, RSS XML advisories, and forecast bulletins (AL, EP, CP).",
    },
    {
        "slug": "noaa-ibtracs",
        "name": "NOAA IBTrACS v04r01",
        "source_type": "cyclone_history",
        "base_url": settings.DATA_SOURCES["NOAA_IBTRACS_NI_URL"],
        "description": "International Best Track Archive for Climate Stewardship (WMO / NOAA NCEI) historical cyclone best-track dataset.",
    },
    {
        "slug": "imd-rsmc",
        "name": "IMD / RSMC New Delhi",
        "source_type": "bulletin",
        "base_url": settings.DATA_SOURCES["IMD_CAP_RSS_URL"],
        "description": "India Meteorological Department Common Alerting Protocol (CAP) RSS alerts and RSMC New Delhi North Indian Ocean cyclone bulletins.",
    },
]


def ensure_default_sources() -> dict[str, DataSource]:
    """Ensure the 4 core real data source rows exist in the database."""
    mapping: dict[str, DataSource] = {}
    for spec in DEFAULT_SOURCES:
        obj, _ = DataSource.objects.get_or_create(
            slug=spec["slug"],
            defaults={
                "name": spec["name"],
                "source_type": spec["source_type"],
                "base_url": spec["base_url"],
                "description": spec["description"],
                "is_active": True,
            },
        )
        mapping[spec["slug"]] = obj
    return mapping


def _record_sync(
    source: DataSource | None,
    command_name: str,
    status: str,
    records: int,
    message: str,
    started_monotonic: float,
) -> SyncLog:
    duration_ms = int((time.monotonic() - started_monotonic) * 1000)
    now = dj_timezone.now()
    if source is not None:
        source.status = "ok" if status == "success" else ("partial" if status == "partial" else "error")
        source.last_synced_at = now
        source.last_message = message[:1000]
        if records > 0 or status == "success":
            source.records_synced = records
        source.save(update_fields=["status", "last_synced_at", "last_message", "records_synced", "updated_at"])
    return SyncLog.objects.create(
        source=source,
        command_name=command_name,
        status=status,
        records_processed=records,
        message=message[:2000],
        duration_ms=duration_ms,
        finished_at=now,
    )


def sync_satellite_layers() -> dict:
    """Verify & upsert real NASA GIBS satellite imagery layers."""
    sources = ensure_default_sources()
    src = sources["nasa-gibs"]
    t0 = time.monotonic()
    provider = NasaGibsProvider()
    try:
        layers, summary = provider.fetch_layers()
        count = 0
        with transaction.atomic():
            for item in layers:
                verified = item.pop("verified_live", False)
                SatelliteLayer.objects.update_or_create(
                    layer_id=item["layer_id"],
                    defaults={**item, "source": src, "is_active": True},
                )
                count += 1
        status = "success" if "0 live tiles" not in summary else "partial"
        _record_sync(src, "sync_satellite", status, count, summary, t0)
        return {"status": status, "count": count, "message": summary}
    except Exception as exc:
        msg = f"Satellite layer sync failed: {exc}"
        logger.exception(msg)
        _record_sync(src, "sync_satellite", "failed", 0, msg, t0)
        return {"status": "failed", "count": 0, "message": msg}


def _upsert_cyclone_with_points(storm: dict) -> tuple[Cyclone, int]:
    """Upsert a Cyclone record and its historical best-track points."""
    points = storm.get("points") or []
    cyclone, _ = Cyclone.objects.update_or_create(
        external_id=storm["external_id"],
        defaults={
            "name": storm["name"],
            "basin": storm.get("basin", "NI"),
            "subbasin": storm.get("subbasin", ""),
            "season": storm["season"],
            "status": storm.get("status", "historical"),
            "classification": storm.get("classification", ""),
            "max_wind_kt": storm.get("max_wind_kt"),
            "min_pressure_hpa": storm.get("min_pressure_hpa"),
            "current_lat": storm.get("current_lat", storm.get("latitude")),
            "current_lon": storm.get("current_lon", storm.get("longitude")),
            "movement_dir": storm.get("movement_dir", ""),
            "movement_speed_kt": storm.get("movement_speed_kt"),
            "started_at": storm.get("started_at"),
            "ended_at": storm.get("ended_at"),
            "last_observed_at": storm.get("last_observed_at", storm.get("observed_at")),
            "source_name": storm.get("source_name", "NOAA IBTrACS"),
            "source_url": storm.get("source_url", storm.get("advisory_url", "")),
            "is_active_live": bool(storm.get("is_active_live", False)),
        },
    )

    if not points:
        return cyclone, 0

    existing_keys = set(
        CycloneTrackPoint.objects.filter(cyclone=cyclone).values_list("observed_at", "source_name")
    )
    to_create: list[CycloneTrackPoint] = []
    for p in points:
        key = (p["observed_at"], p.get("source_name", cyclone.source_name))
        if key in existing_keys:
            continue
        to_create.append(
            CycloneTrackPoint(
                cyclone=cyclone,
                observed_at=p["observed_at"],
                latitude=p["latitude"],
                longitude=p["longitude"],
                wind_kt=p.get("wind_kt"),
                pressure_hpa=p.get("pressure_hpa"),
                classification=p.get("classification", ""),
                storm_nature=p.get("storm_nature", ""),
                source_name=p.get("source_name", cyclone.source_name),
                raw_metadata=p.get("raw_metadata", {}),
            )
        )
    if to_create:
        CycloneTrackPoint.objects.bulk_create(to_create, ignore_conflicts=True)
    return cyclone, len(to_create)


def sync_live_noaa_cyclones() -> dict:
    """Sync live active storms & RSS bulletins from NOAA NHC."""
    sources = ensure_default_sources()
    src = sources["noaa-nhc"]
    t0 = time.monotonic()
    provider = NoaaNhcProvider()
    notes: list[str] = []
    total = 0
    errors = 0

    try:
        active_storms, msg = provider.fetch_active_storms()
        notes.append(msg)
        active_ext_ids: list[str] = []
        with transaction.atomic():
            for storm in active_storms:
                storm["source_name"] = "NOAA NHC Live"
                storm["is_active_live"] = True
                obs_dt = storm.get("observed_at") or dj_timezone.now()
                if storm.get("latitude") is not None and storm.get("longitude") is not None:
                    storm["points"] = [
                        {
                            "observed_at": obs_dt,
                            "latitude": storm["latitude"],
                            "longitude": storm["longitude"],
                            "wind_kt": storm.get("max_wind_kt"),
                            "pressure_hpa": storm.get("min_pressure_hpa"),
                            "classification": storm.get("classification", ""),
                            "storm_nature": "TS",
                            "source_name": "NOAA NHC Live",
                            "raw_metadata": {"storm_id": storm.get("storm_id")},
                        }
                    ]
                _cyclone, _pts = _upsert_cyclone_with_points(storm)
                active_ext_ids.append(storm["external_id"])
                total += 1

            # Mark previously active NOAA live storms no longer in CurrentStorms as dissipated
            stale_qs = Cyclone.objects.filter(source_name="NOAA NHC Live", is_active_live=True)
            if active_ext_ids:
                stale_qs = stale_qs.exclude(external_id__in=active_ext_ids)
            stale_qs.update(is_active_live=False, status="dissipated")
    except Exception as exc:
        errors += 1
        notes.append(f"CurrentStorms error: {exc}")

    try:
        bulletins, b_msg = provider.fetch_bulletins(limit_per_basin=10)
        notes.append(b_msg)
        for item in bulletins:
            Bulletin.objects.update_or_create(
                external_id=item["external_id"],
                defaults={
                    "source": src,
                    "title": item["title"],
                    "basin": item["basin"],
                    "summary": item["summary"],
                    "raw_text": item["raw_text"],
                    "url": item["url"],
                    "severity": item["severity"],
                    "published_at": item["published_at"],
                    "parsed_data": item["parsed_data"],
                },
            )
            total += 1
    except Exception as exc:
        errors += 1
        notes.append(f"RSS error: {exc}")

    status = "failed" if errors >= 2 else ("partial" if errors == 1 else "success")
    summary = " | ".join(notes)
    _record_sync(src, "sync_cyclones", status, total, summary, t0)
    return {"status": status, "count": total, "message": summary}


def sync_ibtracs_history(min_ni_season: int = 2019, max_ni: int = 35, max_global: int = 35) -> dict:
    """Sync real historical best-track cyclones from NOAA IBTrACS v04r01."""
    sources = ensure_default_sources()
    src = sources["noaa-ibtracs"]
    t0 = time.monotonic()
    provider = IbtracsProvider()
    notes: list[str] = []
    storm_count = 0
    point_count = 0
    errors = 0

    try:
        ni_storms, ni_msg = provider.fetch_north_indian_history(
            min_season=min_ni_season,
            max_storms=max_ni,
        )
        notes.append(ni_msg)
        with transaction.atomic():
            for storm in ni_storms:
                _c, pts = _upsert_cyclone_with_points(storm)
                storm_count += 1
                point_count += pts
    except Exception as exc:
        errors += 1
        notes.append(f"IBTrACS NI error: {exc}")
        logger.warning("IBTrACS NI sync failed: %s", exc)

    try:
        global_storms, gl_msg = provider.fetch_recent_global(max_storms=max_global)
        notes.append(gl_msg)
        with transaction.atomic():
            for storm in global_storms:
                _c, pts = _upsert_cyclone_with_points(storm)
                storm_count += 1
                point_count += pts
    except Exception as exc:
        errors += 1
        notes.append(f"IBTrACS last3years error: {exc}")
        logger.warning("IBTrACS global sync failed: %s", exc)

    summary = f"{' | '.join(notes)} (Upserted {storm_count} storm records, {point_count} new track points.)"
    status = "failed" if errors >= 2 else ("partial" if errors == 1 else "success")
    _record_sync(src, "sync_cyclones", status, storm_count, summary, t0)
    return {"status": status, "count": storm_count, "points": point_count, "message": summary}


def sync_imd_bulletins() -> dict:
    """Sync real IMD CAP RSS alerts & RSMC New Delhi bulletin links."""
    sources = ensure_default_sources()
    src = sources["imd-rsmc"]
    t0 = time.monotonic()
    provider = ImdProvider()
    try:
        items, msg = provider.fetch_bulletins(limit=25)
        saved = 0
        for item in items:
            Bulletin.objects.update_or_create(
                external_id=item["external_id"],
                defaults={
                    "source": src,
                    "title": item["title"],
                    "basin": item["basin"],
                    "summary": item["summary"],
                    "raw_text": item["raw_text"],
                    "url": item["url"],
                    "severity": item["severity"],
                    "published_at": item["published_at"],
                    "parsed_data": item["parsed_data"],
                },
            )
            saved += 1
        status = "success" if saved > 0 else "partial"
        _record_sync(src, "sync_cyclones", status, saved, msg, t0)
        return {"status": status, "count": saved, "message": msg}
    except Exception as exc:
        msg = f"IMD bulletin sync failed: {exc}"
        logger.warning(msg)
        _record_sync(src, "sync_cyclones", "failed", 0, msg, t0)
        return {"status": "failed", "count": 0, "message": msg}


def _unwrap_lon(lon: float, ref_lon: float) -> float:
    out = lon
    while out - ref_lon > 180.0:
        out -= 360.0
    while out - ref_lon < -180.0:
        out += 360.0
    return out


def _build_cone_geojson(points: list[dict]) -> dict:
    """Build a GeoJSON Polygon approximating the forecast cone of uncertainty."""
    if len(points) < 2:
        return {}
    left_side: list[list[float]] = []
    right_side: list[list[float]] = []

    # Unwrap longitudes continuously so cones never jump 360° across the antimeridian
    unwrapped: list[dict] = []
    prev_lon = points[0]["longitude"]
    for pt in points:
        u_lon = _unwrap_lon(pt["longitude"], prev_lon)
        prev_lon = u_lon
        unwrapped.append({**pt, "longitude": u_lon})

    for i, pt in enumerate(unwrapped):
        lat = pt["latitude"]
        lon = pt["longitude"]
        radius_deg = max(pt.get("uncertainty_radius_km", 45.0), 25.0) / 111.0
        cos_lat = max(math.cos(math.radians(lat)), 0.25)

        if i < len(unwrapped) - 1:
            dlat = unwrapped[i + 1]["latitude"] - lat
            dlon = (unwrapped[i + 1]["longitude"] - lon) * cos_lat
        else:
            dlat = lat - unwrapped[i - 1]["latitude"]
            dlon = (lon - unwrapped[i - 1]["longitude"]) * cos_lat

        norm = math.hypot(dlat, dlon) or 1.0
        perp_lat = -dlon / norm
        perp_lon = (dlat / norm) / cos_lat

        left_side.append([round(lon + perp_lon * radius_deg, 3), round(lat + perp_lat * radius_deg, 3)])
        right_side.append([round(lon - perp_lon * radius_deg, 3), round(lat - perp_lat * radius_deg, 3)])

    ring = left_side + list(reversed(right_side)) + [left_side[0]]
    return {
        "type": "Feature",
        "properties": {"label": "Cone of Uncertainty"},
        "geometry": {"type": "Polygon", "coordinates": [ring]},
    }


def _generate_persistence_forecast(cyclone: Cyclone) -> Forecast | None:
    """Generate a transparent kinematic vector-persistence trajectory projection.

    Uses the last observed IBTrACS/NHC best-track positions to extrapolate
    future +12h, +24h, +36h, +48h, +72h positions and NHC-like climatological
    uncertainty radii. Clearly flagged `is_experimental=True`.
    """
    pts = list(cyclone.track_points.order_by("observed_at"))
    if len(pts) < 3:
        return None

    # Use last up to 4 points with unwrapped longitudes to estimate smoothed velocity vector
    recent = pts[-4:]
    total_dt_hr = (recent[-1].observed_at - recent[0].observed_at).total_seconds() / 3600.0
    if total_dt_hr <= 0:
        return None

    unwrapped_lons = [recent[0].longitude]
    for p in recent[1:]:
        unwrapped_lons.append(_unwrap_lon(p.longitude, unwrapped_lons[-1]))

    dlat_per_hr = (recent[-1].latitude - recent[0].latitude) / total_dt_hr
    dlon_per_hr = (unwrapped_lons[-1] - unwrapped_lons[0]) / total_dt_hr
    # Clamp extreme unrealistic jumps
    if abs(dlat_per_hr) > 1.2 or abs(dlon_per_hr) > 1.5:
        return None

    # Wind trend damping
    w_last = recent[-1].wind_kt or cyclone.max_wind_kt or 35.0
    w_prev = recent[0].wind_kt or w_last
    dwind_per_hr = max(min((w_last - w_prev) / total_dt_hr, 0.8), -1.0)
    p_last = recent[-1].pressure_hpa or cyclone.min_pressure_hpa

    issued_at = recent[-1].observed_at
    lead_steps = [12, 24, 36, 48, 72]
    # Typical historical mean track error radii (km) for academic demonstration
    radii_km = {12: 55.0, 24: 95.0, 36: 135.0, 48: 185.0, 72: 270.0}

    forecast_pts: list[dict] = []
    # Include origin (+0h) so the cone starts neatly at the storm center
    origin = {
        "lead_hours": 0,
        "valid_at": issued_at,
        "latitude": round(recent[-1].latitude, 3),
        "longitude": round(recent[-1].longitude, 3),
        "wind_kt": round(w_last, 1),
        "pressure_hpa": round(p_last, 1) if p_last else None,
        "category": recent[-1].classification or cyclone.category_code,
        "uncertainty_radius_km": 22.0,
    }
    forecast_pts.append(origin)

    for lead in lead_steps:
        # Subtle Coriolis poleward recurvature adjustment in Northern/Southern Hemispheres
        hemi = 1.0 if recent[-1].latitude >= 0 else -1.0
        recurv_lat = hemi * 0.0005 * (lead ** 1.4)
        pred_lat = max(min(recent[-1].latitude + dlat_per_hr * lead + recurv_lat, 65.0), -65.0)
        # Keep longitude continuous relative to origin so cones never wrap across the globe
        pred_lon = recent[-1].longitude + dlon_per_hr * lead

        decay = 0.85 ** (lead / 24.0)
        pred_wind = max(round(w_last + dwind_per_hr * lead * decay, 1), 20.0)
        pred_pres = round(p_last - (pred_wind - w_last) * 0.65, 1) if p_last else None

        cat = "D"
        if pred_wind >= 120:
            cat = "SuCS"
        elif pred_wind >= 90:
            cat = "ESCS"
        elif pred_wind >= 64:
            cat = "VSCS"
        elif pred_wind >= 48:
            cat = "SCS"
        elif pred_wind >= 34:
            cat = "CS"
        elif pred_wind >= 28:
            cat = "DD"

        forecast_pts.append(
            {
                "lead_hours": lead,
                "valid_at": issued_at + timedelta(hours=lead),
                "latitude": round(pred_lat, 3),
                "longitude": round(pred_lon, 3),
                "wind_kt": pred_wind,
                "pressure_hpa": pred_pres,
                "category": cat,
                "uncertainty_radius_km": radii_km[lead],
            }
        )

    cone = _build_cone_geojson(forecast_pts)
    forecast, _ = Forecast.objects.update_or_create(
        cyclone=cyclone,
        source_name="ChakraView Trajectory Engine",
        model_name="Kinematic Vector-Persistence (Baseline)",
        issued_at=issued_at,
        defaults={
            "advisory_number": "AUTO",
            "is_experimental": True,
            "summary": (
                f"Experimental 72h track projection derived from the last {len(recent)} "
                f"observed positions of {cyclone.name} ({cyclone.source_name}). "
                "For educational/capstone comparison only; not an official forecast."
            ),
            "source_url": cyclone.source_url,
            "cone_geojson": cone,
        },
    )
    ForecastPoint.objects.filter(forecast=forecast).delete()
    ForecastPoint.objects.bulk_create(
        [ForecastPoint(forecast=forecast, **fp) for fp in forecast_pts]
    )
    return forecast


def sync_forecasts() -> dict:
    """Pull official NOAA NHC forecast advisories (when live) & build baseline projections."""
    sources = ensure_default_sources()
    src = sources["noaa-nhc"]
    t0 = time.monotonic()
    provider = NoaaNhcProvider()
    created_or_updated = 0
    notes: list[str] = []

    # 1. Try official NOAA NHC Forecast/Advisory text for any live active storms
    live_storms = Cyclone.objects.filter(is_active_live=True, source_name="NOAA NHC Live")
    nhc_fc_count = 0
    for cyclone in live_storms:
        if not cyclone.source_url or not cyclone.source_url.startswith("http"):
            continue
        pts = provider.fetch_forecast_points_from_url(
            cyclone.source_url,
            issued_at=cyclone.last_observed_at or dj_timezone.now(),
        )
        if not pts:
            continue
        issued = cyclone.last_observed_at or dj_timezone.now()
        enriched: list[dict] = []
        for fp in pts:
            radius = min(35.0 + fp["lead_hours"] * 3.0, 320.0)
            enriched.append(
                {
                    "lead_hours": fp["lead_hours"],
                    "valid_at": fp["valid_at"],
                    "latitude": fp["latitude"],
                    "longitude": fp["longitude"],
                    "wind_kt": fp.get("wind_kt"),
                    "pressure_hpa": None,
                    "category": "",
                    "uncertainty_radius_km": radius,
                }
            )
        cone = _build_cone_geojson(enriched)
        fc, _ = Forecast.objects.update_or_create(
            cyclone=cyclone,
            source_name="NOAA NHC",
            model_name="Official NHC Forecast Advisory",
            issued_at=issued,
            defaults={
                "advisory_number": "NHC",
                "is_experimental": False,
                "summary": f"Official forecast track parsed from NOAA NHC advisory for {cyclone.name}.",
                "source_url": cyclone.source_url,
                "cone_geojson": cone,
            },
        )
        ForecastPoint.objects.filter(forecast=fc).delete()
        ForecastPoint.objects.bulk_create([ForecastPoint(forecast=fc, **ep) for ep in enriched])
        nhc_fc_count += 1
        created_or_updated += 1
    notes.append(f"Official NOAA NHC forecasts: {nhc_fc_count}")

    # 2. Generate transparent baseline trajectory projections for active + top 12 recent cyclones
    targets = list(Cyclone.objects.filter(is_active_live=True))
    recent_hist = list(
        Cyclone.objects.filter(is_active_live=False)
        .order_by("-last_observed_at", "-season")[:12]
    )
    seen_ids = {c.id for c in targets}
    for c in recent_hist:
        if c.id not in seen_ids:
            targets.append(c)

    baseline_count = 0
    for cyclone in targets:
        fc = _generate_persistence_forecast(cyclone)
        if fc:
            baseline_count += 1
            created_or_updated += 1
    notes.append(f"Experimental trajectory projections: {baseline_count}")

    summary = " | ".join(notes)
    _record_sync(src, "sync_forecasts", "success", created_or_updated, summary, t0)
    return {"status": "success", "count": created_or_updated, "message": summary}
