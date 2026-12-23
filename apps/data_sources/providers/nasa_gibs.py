"""NASA GIBS (Global Imagery Browse Services) satellite imagery provider.

Uses public, keyless NASA EOSDIS GIBS WMTS EPSG:3857 tiles and the
NASA Worldview Snapshot API for downloadable satellite image captures.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests
from django.conf import settings

logger = logging.getLogger("chakraview.sync")

# Curated real NASA EOSDIS GIBS EPSG:3857 satellite layers for cyclone analysis.
GIBS_LAYER_CATALOG = [
    {
        "layer_id": "VIIRS_SNPP_CorrectedReflectance_TrueColor",
        "title": "VIIRS SNPP True Color (Daily)",
        "description": "True-color visible reflectance imagery from Suomi NPP VIIRS sensor (375m).",
        "category": "visible",
        "tile_matrix_set": "GoogleMapsCompatible_Level9",
        "image_format": "jpeg",
        "min_zoom": 1,
        "max_zoom": 9,
        "date_lag_days": 1,
        "supports_subdaily": False,
        "is_overlay": False,
        "default_opacity": 1.0,
        "display_order": 1,
    },
    {
        "layer_id": "MODIS_Terra_CorrectedReflectance_TrueColor",
        "title": "MODIS Terra True Color (Daily)",
        "description": "Global daytime visible imagery from NASA Terra MODIS instrument (250m).",
        "category": "visible",
        "tile_matrix_set": "GoogleMapsCompatible_Level9",
        "image_format": "jpeg",
        "min_zoom": 1,
        "max_zoom": 9,
        "date_lag_days": 1,
        "supports_subdaily": False,
        "is_overlay": False,
        "default_opacity": 1.0,
        "display_order": 2,
    },
    {
        "layer_id": "Himawari_AHI_Band13_Clean_Infrared",
        "title": "Himawari-9 Band 13 Clean IR",
        "description": "Geostationary clean infrared (10.4 µm) cloud-top view covering Bay of Bengal & Western Pacific.",
        "category": "infrared",
        "tile_matrix_set": "GoogleMapsCompatible_Level6",
        "image_format": "png",
        "min_zoom": 1,
        "max_zoom": 6,
        "date_lag_days": 1,
        "supports_subdaily": True,
        "is_overlay": True,
        "default_opacity": 0.85,
        "display_order": 3,
    },
    {
        "layer_id": "GOES-East_ABI_GeoColor",
        "title": "GOES-East ABI GeoColor",
        "description": "True-color daytime / multispectral IR nighttime view for Atlantic & Eastern Pacific cyclones.",
        "category": "visible",
        "tile_matrix_set": "GoogleMapsCompatible_Level7",
        "image_format": "png",
        "min_zoom": 1,
        "max_zoom": 7,
        "date_lag_days": 1,
        "supports_subdaily": True,
        "is_overlay": True,
        "default_opacity": 0.85,
        "display_order": 4,
    },
    {
        "layer_id": "IMERG_Precipitation_Rate",
        "title": "GPM IMERG Precipitation Rate",
        "description": "Multi-satellite rainfall rate (mm/hr) highlighting cyclone rainbands and eyewall convection.",
        "category": "precipitation",
        "tile_matrix_set": "GoogleMapsCompatible_Level6",
        "image_format": "png",
        "min_zoom": 1,
        "max_zoom": 6,
        "date_lag_days": 2,
        "supports_subdaily": False,
        "is_overlay": True,
        "default_opacity": 0.72,
        "display_order": 5,
    },
    {
        "layer_id": "GHRSST_L4_MUR_Sea_Surface_Temperature",
        "title": "GHRSST Sea Surface Temperature (L4 MUR)",
        "description": "Global foundation sea surface temperature (°C) — warm pools (>26.5°C) fuel tropical cyclogenesis.",
        "category": "sst",
        "tile_matrix_set": "GoogleMapsCompatible_Level7",
        "image_format": "png",
        "min_zoom": 1,
        "max_zoom": 7,
        "date_lag_days": 2,
        "supports_subdaily": False,
        "is_overlay": True,
        "default_opacity": 0.65,
        "display_order": 6,
    },
]

# Predefined cyclone basin bounding boxes (south, west, north, east) for Worldview snapshots
BASIN_BBOXES = {
    "NI": {"label": "North Indian Ocean (Bay of Bengal & Arabian Sea)", "bbox": (0, 50, 28, 102)},
    "BOB": {"label": "Bay of Bengal", "bbox": (4, 78, 25, 100)},
    "AS": {"label": "Arabian Sea", "bbox": (4, 52, 26, 78)},
    "AL": {"label": "North Atlantic & Gulf", "bbox": (8, -98, 42, -30)},
    "EP": {"label": "Eastern Pacific", "bbox": (5, -135, 32, -85)},
    "WP": {"label": "Western Pacific", "bbox": (5, 105, 38, 160)},
}


class NasaGibsProvider:
    """Client for NASA EOSDIS GIBS WMTS metadata and Worldview snapshots."""

    def __init__(self) -> None:
        cfg = settings.DATA_SOURCES
        self.wmts_base = cfg["NASA_GIBS_WMTS_URL"].rstrip("/")
        self.capabilities_url = cfg["NASA_GIBS_CAPABILITIES_URL"]
        self.snapshot_base = cfg["NASA_WORLDVIEW_SNAPSHOT_URL"]
        self.timeout = cfg["TIMEOUT"]
        self.headers = {"User-Agent": cfg["USER_AGENT"]}

    def build_tile_url_template(self, layer_id: str, tile_matrix_set: str, image_format: str) -> str:
        return (
            f"{self.wmts_base}/{layer_id}/default/{{time}}/"
            f"{tile_matrix_set}/{{z}}/{{y}}/{{x}}.{image_format}"
        )

    def build_snapshot_url(
        self,
        layer_id: str,
        bbox: tuple[float, float, float, float],
        target_date: str | None = None,
        width: int = 960,
        height: int = 540,
        image_format: str = "image/jpeg",
    ) -> str:
        """Build a real NASA Worldview Snapshot API URL (no API key needed)."""
        if not target_date:
            target_date = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
        south, west, north, east = bbox
        params = {
            "REQUEST": "GetSnapshot",
            "TIME": target_date,
            "BBOX": f"{south},{west},{north},{east}",
            "CRS": "EPSG:4326",
            "LAYERS": f"{layer_id},Coastlines_15m",
            "WRAP": "day,none",
            "FORMAT": image_format,
            "WIDTH": str(width),
            "HEIGHT": str(height),
        }
        return f"{self.snapshot_base}?{urlencode(params)}"

    def probe_live_tile(self, layer_id: str, tile_matrix_set: str, image_format: str, date_str: str) -> bool:
        """Verify that a real tile responds HTTP 200 on NASA GIBS."""
        url = (
            self.build_tile_url_template(layer_id, tile_matrix_set, image_format)
            .replace("{s}", "a")
            .replace("{time}", date_str)
            .replace("{z}", "2")
            .replace("{y}", "1")
            .replace("{x}", "2")
        )
        try:
            resp = requests.head(url, headers=self.headers, timeout=10, allow_redirects=True)
            if resp.status_code == 200:
                return True
            if resp.status_code in (405, 403):
                resp = requests.get(url, headers=self.headers, timeout=10, stream=True)
                ok = resp.status_code == 200
                resp.close()
                return ok
            return False
        except requests.RequestException as exc:
            logger.warning("NASA GIBS tile probe failed for %s (%s): %s", layer_id, date_str, exc)
            return False

    def _fetch_capabilities_metadata(self, target_ids: set[str]) -> dict[str, dict]:
        """Read exact Format, TileMatrixSet, and latest Default time from NASA GIBS WMTSCapabilities."""
        meta: dict[str, dict] = {}
        try:
            resp = requests.get(self.capabilities_url, headers=self.headers, timeout=max(self.timeout, 30))
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            wmts = "{http://www.opengis.net/wmts/1.0}"
            ows = "{http://www.opengis.net/ows/1.1}"
            for el in root.findall(f".//{wmts}Layer"):
                ident = el.findtext(f"{ows}Identifier")
                if ident not in target_ids:
                    continue
                fmt_raw = el.findtext(f"{wmts}Format") or ""
                fmt = "png" if "png" in fmt_raw else ("jpeg" if "jpeg" in fmt_raw or "jpg" in fmt_raw else "")
                tms = el.findtext(f"{wmts}TileMatrixSetLink/{wmts}TileMatrixSet") or ""
                default_time = el.findtext(f"{wmts}Dimension/{wmts}Default") or ""
                meta[ident] = {
                    "image_format": fmt,
                    "tile_matrix_set": tms,
                    "default_time": default_time,
                }
        except Exception as exc:
            logger.warning("NASA GIBS WMTSCapabilities lookup failed: %s", exc)
        return meta

    def fetch_layers(self) -> tuple[list[dict], str]:
        """Return verified catalog metadata using live NASA GIBS WMTSCapabilities dates."""
        now_utc = datetime.now(timezone.utc)
        target_ids = {spec["layer_id"] for spec in GIBS_LAYER_CATALOG}
        caps = self._fetch_capabilities_metadata(target_ids)
        verified_count = 0
        layers: list[dict] = []

        for spec in GIBS_LAYER_CATALOG:
            cap = caps.get(spec["layer_id"], {})
            image_format = cap.get("image_format") or spec["image_format"]
            tile_matrix_set = cap.get("tile_matrix_set") or spec["tile_matrix_set"]
            max_zoom = spec["max_zoom"]
            if "Level" in tile_matrix_set:
                try:
                    max_zoom = int(tile_matrix_set.split("Level")[-1])
                except ValueError:
                    pass

            cap_default = cap.get("default_time") or ""
            cap_date = cap_default[:10] if len(cap_default) >= 10 else ""
            candidates: list[str] = []
            if cap_date:
                # For daily polar-orbiting visible layers, step back 1 day to prefer a complete global mosaic
                if spec["category"] == "visible" and not spec["supports_subdaily"]:
                    try:
                        prev_day = (datetime.strptime(cap_date, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
                        candidates.append(prev_day)
                    except ValueError:
                        pass
                candidates.append(cap_date)
            for offset in range(spec["date_lag_days"], spec["date_lag_days"] + 4):
                c = (now_utc - timedelta(days=offset)).strftime("%Y-%m-%d")
                if c not in candidates:
                    candidates.append(c)
            candidates.append("default")

            chosen_date = cap_date or candidates[0]
            live_ok = False
            for candidate in candidates:
                if self.probe_live_tile(
                    spec["layer_id"],
                    tile_matrix_set,
                    image_format,
                    candidate,
                ):
                    chosen_date = candidate
                    live_ok = True
                    verified_count += 1
                    break

            layers.append(
                {
                    "layer_id": spec["layer_id"],
                    "title": spec["title"],
                    "description": spec["description"],
                    "category": spec["category"],
                    "tile_matrix_set": tile_matrix_set,
                    "image_format": image_format,
                    "min_zoom": spec["min_zoom"],
                    "max_zoom": max_zoom,
                    "latest_date": chosen_date,
                    "supports_subdaily": spec["supports_subdaily"],
                    "is_overlay": spec["is_overlay"],
                    "default_opacity": spec["default_opacity"],
                    "display_order": spec["display_order"],
                    "wmts_url_template": self.build_tile_url_template(
                        spec["layer_id"],
                        tile_matrix_set,
                        image_format,
                    ),
                    "attribution": "Imagery courtesy NASA EOSDIS GIBS / Worldview",
                    "verified_live": live_ok,
                }
            )

        summary = (
            f"Configured {len(layers)} NASA GIBS satellite layers "
            f"({verified_count} live tiles verified HTTP 200)."
        )
        logger.info(summary)
        return layers, summary
