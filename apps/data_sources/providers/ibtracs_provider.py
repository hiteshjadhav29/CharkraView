"""NOAA NCEI IBTrACS v04r01 real historical tropical cyclone archive provider."""

from __future__ import annotations

import csv
import logging
from collections import defaultdict
from datetime import datetime, timezone

import requests
from django.conf import settings

logger = logging.getLogger("chakraview.sync")


def _safe_float(value: str | None) -> float | None:
    if value is None:
        return None
    s = value.strip()
    if not s or s in {"-999", "NaN", "nan", " "}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _parse_iso_time(value: str | None) -> datetime | None:
    if not value:
        return None
    s = value.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _classify_from_wind(wind_kt: float | None) -> str:
    if wind_kt is None:
        return "TD"
    if wind_kt >= 120:
        return "SuCS"
    if wind_kt >= 90:
        return "ESCS"
    if wind_kt >= 64:
        return "VSCS"
    if wind_kt >= 48:
        return "SCS"
    if wind_kt >= 34:
        return "CS"
    if wind_kt >= 28:
        return "DD"
    return "D"


class IbtracsProvider:
    """Streams real IBTrACS v04r01 CSV files from NOAA NCEI without excessive RAM usage."""

    def __init__(self) -> None:
        cfg = settings.DATA_SOURCES
        self.last3_url = cfg["NOAA_IBTRACS_LAST3_URL"]
        self.ni_url = cfg["NOAA_IBTRACS_NI_URL"]
        self.timeout = max(cfg["TIMEOUT"], 45)
        self.headers = {"User-Agent": cfg["USER_AGENT"]}

    def _stream_csv(
        self,
        url: str,
        min_season: int,
        basin_filter: str | None = None,
        max_storms: int = 80,
        only_named: bool = False,
        source_label: str = "NOAA IBTrACS v04r01",
    ) -> list[dict]:
        storms: dict[str, dict] = {}
        points_by_storm: dict[str, list[dict]] = defaultdict(list)

        logger.info("Streaming IBTrACS CSV from %s (min_season=%s)...", url, min_season)
        with requests.get(
            url,
            headers=self.headers,
            timeout=self.timeout,
            stream=True,
        ) as resp:
            resp.raise_for_status()
            resp.encoding = "utf-8"
            lines = resp.iter_lines(decode_unicode=True)
            header = next(lines, None)
            if not header:
                return []
            columns = [c.strip() for c in next(csv.reader([header]))]
            # Row 2 in IBTrACS CSV is units metadata row; skip it.
            _units_row = next(lines, None)

            col_idx = {name: i for i, name in enumerate(columns)}

            def get_col(row: list[str], name: str) -> str:
                idx = col_idx.get(name)
                if idx is None or idx >= len(row):
                    return ""
                return row[idx].strip()

            reader = csv.reader(lines)
            for row in reader:
                if not row or len(row) < 10:
                    continue
                sid = get_col(row, "SID")
                if not sid:
                    continue
                season_raw = get_col(row, "SEASON")
                if not season_raw.isdigit():
                    continue
                season = int(season_raw)
                if season < min_season:
                    continue

                basin = get_col(row, "BASIN") or "NI"
                if basin_filter and basin != basin_filter:
                    continue

                raw_name = get_col(row, "NAME")
                if only_named and (not raw_name or raw_name.upper() in {"UNNAMED", "NOT_NAMED"}):
                    continue
                display_name = (
                    f"Unnamed ({sid[-6:]})"
                    if not raw_name or raw_name.upper() in {"UNNAMED", "NOT_NAMED"}
                    else raw_name.title()
                )

                obs_dt = _parse_iso_time(get_col(row, "ISO_TIME"))
                lat = _safe_float(get_col(row, "LAT"))
                lon = _safe_float(get_col(row, "LON"))
                if obs_dt is None or lat is None or lon is None:
                    continue

                # Prefer WMO official wind/pressure; fall back to USA or NEWDELHI agencies
                wind = (
                    _safe_float(get_col(row, "WMO_WIND"))
                    or _safe_float(get_col(row, "USA_WIND"))
                    or _safe_float(get_col(row, "NEWDELHI_WIND"))
                    or _safe_float(get_col(row, "REUNION_WIND"))
                )
                pressure = (
                    _safe_float(get_col(row, "WMO_PRES"))
                    or _safe_float(get_col(row, "USA_PRES"))
                    or _safe_float(get_col(row, "NEWDELHI_PRES"))
                    or _safe_float(get_col(row, "REUNION_PRES"))
                )
                nature = get_col(row, "NATURE")
                subbasin = get_col(row, "SUBBASIN")
                storm_speed = _safe_float(get_col(row, "STORM_SPEED"))
                storm_dir = get_col(row, "STORM_DIR")

                if sid not in storms:
                    storms[sid] = {
                        "external_id": f"ibtracs:{sid}",
                        "sid": sid,
                        "name": display_name,
                        "basin": basin if basin in {"NI", "AL", "EP", "CP", "WP", "SI", "SP", "SA"} else "OT",
                        "subbasin": subbasin,
                        "season": season,
                        "status": "historical",
                        "source_name": source_label,
                        "source_url": url,
                        "max_wind_kt": wind,
                        "min_pressure_hpa": pressure,
                        "started_at": obs_dt,
                        "ended_at": obs_dt,
                        "last_observed_at": obs_dt,
                        "current_lat": lat,
                        "current_lon": lon,
                        "movement_dir": f"{storm_dir}°" if storm_dir else "",
                        "movement_speed_kt": storm_speed,
                    }
                else:
                    s = storms[sid]
                    if wind is not None and (s["max_wind_kt"] is None or wind > s["max_wind_kt"]):
                        s["max_wind_kt"] = wind
                    if pressure is not None and (
                        s["min_pressure_hpa"] is None or pressure < s["min_pressure_hpa"]
                    ):
                        s["min_pressure_hpa"] = pressure
                    if obs_dt < s["started_at"]:
                        s["started_at"] = obs_dt
                    if obs_dt >= s["last_observed_at"]:
                        s["last_observed_at"] = obs_dt
                        s["ended_at"] = obs_dt
                        s["current_lat"] = lat
                        s["current_lon"] = lon
                        if storm_speed is not None:
                            s["movement_speed_kt"] = storm_speed
                        if storm_dir:
                            s["movement_dir"] = f"{storm_dir}°"

                # Keep 6-hourly synoptic points (or every row if fewer points) to stay compact
                points_by_storm[sid].append(
                    {
                        "observed_at": obs_dt,
                        "latitude": round(lat, 3),
                        "longitude": round(lon, 3),
                        "wind_kt": wind,
                        "pressure_hpa": pressure,
                        "classification": _classify_from_wind(wind),
                        "storm_nature": nature,
                        "source_name": source_label,
                        "raw_metadata": {"subbasin": subbasin, "speed_kt": storm_speed},
                    }
                )

        # Rank storms by recency + peak intensity, keep top max_storms
        ranked = sorted(
            storms.values(),
            key=lambda x: (x["season"], x["last_observed_at"], x["max_wind_kt"] or 0),
            reverse=True,
        )[:max_storms]

        output: list[dict] = []
        for s in ranked:
            pts = sorted(points_by_storm[s["sid"]], key=lambda p: p["observed_at"])
            # Downsample very dense 3-hourly tracks to 6-hourly where appropriate
            filtered_pts = [p for p in pts if p["observed_at"].hour % 6 == 0]
            if len(filtered_pts) < 4:
                filtered_pts = pts
            s["classification"] = _classify_from_wind(s["max_wind_kt"])
            s["points"] = filtered_pts
            output.append(s)

        return output

    def fetch_recent_global(self, min_season: int | None = None, max_storms: int = 45) -> tuple[list[dict], str]:
        if min_season is None:
            min_season = datetime.now(timezone.utc).year - 2
        storms = self._stream_csv(
            self.last3_url,
            min_season=min_season,
            max_storms=max_storms,
            only_named=True,
            source_label="NOAA IBTrACS (Global Recent)",
        )
        msg = f"Fetched {len(storms)} recent global cyclones from NOAA IBTrACS v04r01."
        logger.info(msg)
        return storms, msg

    def fetch_north_indian_history(self, min_season: int = 2018, max_storms: int = 40) -> tuple[list[dict], str]:
        storms = self._stream_csv(
            self.ni_url,
            min_season=min_season,
            basin_filter="NI",
            max_storms=max_storms,
            only_named=False,
            source_label="NOAA IBTrACS (North Indian Ocean)",
        )
        msg = f"Fetched {len(storms)} North Indian Ocean cyclones (>={min_season}) from NOAA IBTrACS v04r01."
        logger.info(msg)
        return storms, msg
