"""Parsers for NOAA NHC CurrentStorms JSON, RSS XML feeds, and advisories."""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

from .bulletin_parser import (
    extract_forecast_valid_lines,
    parse_bulletin_metrics,
    safe_parse_datetime,
)


def infer_basin_from_nhc_id(storm_id: str) -> str:
    """Infer basin code from NOAA NHC storm identifier (e.g., al042026)."""
    prefix = (storm_id or "")[:2].upper()
    if prefix in {"AL", "EP", "CP", "WP"}:
        return prefix
    return "OT"


def parse_nhc_current_storms(payload: dict) -> list[dict]:
    """Parse https://www.nhc.noaa.gov/CurrentStorms.json payload."""
    active_storms = payload.get("activeStorms") if isinstance(payload, dict) else []
    if not isinstance(active_storms, list):
        return []

    parsed: list[dict] = []
    for item in active_storms:
        storm_id = str(item.get("id") or "").strip().lower()
        if not storm_id:
            continue
        name = str(item.get("name") or storm_id.upper()).strip()
        basin = infer_basin_from_nhc_id(storm_id)
        last_update = safe_parse_datetime(item.get("lastUpdate"))
        season = last_update.year if last_update else int(storm_id[-4:]) if storm_id[-4:].isdigit() else 2026

        lat = item.get("latitudeNumeric")
        lon = item.get("longitudeNumeric")
        try:
            lat = float(lat) if lat is not None else None
            lon = float(lon) if lon is not None else None
        except (TypeError, ValueError):
            lat, lon = None, None

        intensity = item.get("intensity")
        pressure = item.get("pressure")
        try:
            intensity = float(intensity) if intensity not in (None, "", "-999") else None
        except (TypeError, ValueError):
            intensity = None
        try:
            pressure = float(pressure) if pressure not in (None, "", "-999") else None
        except (TypeError, ValueError):
            pressure = None

        movement_dir = str(item.get("movementDir") or "").strip()
        movement_speed = item.get("movementSpeed")
        try:
            movement_speed = float(movement_speed) if movement_speed not in (None, "") else None
        except (TypeError, ValueError):
            movement_speed = None

        classification = str(item.get("classification") or "TC").strip().upper()
        advisory_url = ""
        forecast_advisory = item.get("forecastAdvisory") or {}
        if isinstance(forecast_advisory, dict):
            advisory_url = str(forecast_advisory.get("url") or "").strip()
        public_advisory = item.get("publicAdvisory") or {}
        if not advisory_url and isinstance(public_advisory, dict):
            advisory_url = str(public_advisory.get("url") or "").strip()

        parsed.append(
            {
                "external_id": f"nhc:{storm_id}",
                "storm_id": storm_id,
                "name": name.title() if name.isupper() else name,
                "basin": basin,
                "season": season,
                "status": "disturbance" if classification in {"LO", "WV", "DB"} else "active",
                "classification": classification,
                "max_wind_kt": intensity,
                "min_pressure_hpa": pressure,
                "latitude": lat,
                "longitude": lon,
                "movement_dir": movement_dir,
                "movement_speed_kt": movement_speed,
                "observed_at": last_update,
                "advisory_url": advisory_url,
                "forecast_advisory_url": (
                    forecast_advisory.get("url", "") if isinstance(forecast_advisory, dict) else ""
                ),
                "raw": item,
            }
        )
    return parsed


def parse_nhc_rss(xml_text: str, basin: str = "AL", limit: int = 20) -> list[dict]:
    """Parse NOAA NHC basin RSS feed (index-at.xml / index-ep.xml / index-cp.xml)."""
    if not xml_text:
        return []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    bulletins: list[dict] = []
    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        desc = (item.findtext("description") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        guid = (item.findtext("guid") or link or f"{basin}:{title}:{pub_date}").strip()

        clean_desc = BeautifulSoup(desc, "html.parser").get_text(" ", strip=True)
        published_at = safe_parse_datetime(pub_date)
        metrics = parse_bulletin_metrics(f"{title} {clean_desc}")
        forecast_points = extract_forecast_valid_lines(clean_desc, issued_at=published_at)

        ext_id = "nhc-rss:" + hashlib.sha256(guid.encode("utf-8")).hexdigest()[:24]
        bulletins.append(
            {
                "external_id": ext_id,
                "title": title[:290] or f"NOAA NHC {basin} Update",
                "summary": clean_desc[:800],
                "raw_text": clean_desc[:4000],
                "url": link,
                "basin": basin,
                "severity": metrics["severity"],
                "published_at": published_at,
                "parsed_data": {
                    **metrics,
                    "feed": f"NOAA NHC RSS ({basin})",
                    "forecast_points_count": len(forecast_points),
                },
            }
        )
    return bulletins


def parse_nhc_forecast_advisory_text(text: str, issued_at=None) -> list[dict]:
    """Extract forecast points from a NOAA NHC Forecast/Advisory (TCM) text product."""
    return extract_forecast_valid_lines(text, issued_at=issued_at)
