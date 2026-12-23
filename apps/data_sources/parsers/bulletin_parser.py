"""Shared text parsing helpers for tropical cyclone bulletins and advisories."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from dateutil import parser as dt_parser


LAT_LON_RE = re.compile(
    r"(?P<lat>\d{1,2}(?:\.\d+)?)\s*°?\s*(?P<lat_dir>[NS])"
    r"[\s,/]*(?:and\s+)?(?:long(?:itude)?\.?\s*)?"
    r"(?P<lon>\d{1,3}(?:\.\d+)?)\s*°?\s*(?P<lon_dir>[EW])",
    re.IGNORECASE,
)

WIND_KT_RE = re.compile(
    r"(?P<wind>\d{2,3})\s*(?:kt|kts|knots)\b",
    re.IGNORECASE,
)

WIND_KMPH_RE = re.compile(
    r"(?P<wind>\d{2,3})\s*(?:-\s*\d{2,3}\s*)?(?:kmph|km/h|kph)\b",
    re.IGNORECASE,
)

PRESSURE_RE = re.compile(
    r"(?P<pressure>8\d{2}|9\d{2}|10[0-5]\d)\s*(?:hpa|mb|mbar)\b",
    re.IGNORECASE,
)

FORECAST_VALID_RE = re.compile(
    r"FORECAST\s+VALID\s+(?P<day>\d{1,2})/(?P<hour>\d{2})(?P<minute>\d{2})Z\s+"
    r"(?P<lat>\d{1,2}\.\d)(?P<lat_dir>[NS])\s+"
    r"(?P<lon>\d{1,3}\.\d)(?P<lon_dir>[EW])"
    r"(?:.*?(?:MAX\s+WIND\s+(?P<wind>\d{2,3})\s*KT))?",
    re.IGNORECASE | re.DOTALL,
)

IMD_STAGE_CODES = {
    "super cyclonic storm": "SuCS",
    "extremely severe cyclonic storm": "ESCS",
    "very severe cyclonic storm": "VSCS",
    "severe cyclonic storm": "SCS",
    "cyclonic storm": "CS",
    "deep depression": "DD",
    "depression": "D",
    "well marked low": "WML",
    "low pressure area": "LPA",
}


def parse_lat_lon(text: str) -> tuple[float | None, float | None]:
    """Extract first latitude/longitude pair in decimal degrees from text."""
    if not text:
        return None, None
    match = LAT_LON_RE.search(text)
    if not match:
        return None, None
    lat = float(match.group("lat"))
    if match.group("lat_dir").upper() == "S":
        lat = -lat
    lon = float(match.group("lon"))
    if match.group("lon_dir").upper() == "W":
        lon = -lon
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None, None
    return round(lat, 3), round(lon, 3)


def parse_wind_kt(text: str) -> float | None:
    """Extract maximum sustained wind speed converted to knots."""
    if not text:
        return None
    m_kt = WIND_KT_RE.search(text)
    if m_kt:
        return float(m_kt.group("wind"))
    m_kmph = WIND_KMPH_RE.search(text)
    if m_kmph:
        return round(float(m_kmph.group("wind")) / 1.852, 1)
    return None


def parse_pressure_hpa(text: str) -> float | None:
    """Extract minimum central pressure in hPa/mb."""
    if not text:
        return None
    match = PRESSURE_RE.search(text)
    if match:
        return float(match.group("pressure"))
    return None


def detect_imd_classification(text: str) -> str:
    """Detect IMD cyclone classification label from bulletin text."""
    low = (text or "").lower()
    for phrase, code in IMD_STAGE_CODES.items():
        if phrase in low:
            return code
    return ""


def detect_severity(text: str) -> str:
    """Classify weather bulletin severity from keywords."""
    low = (text or "").lower()
    if any(k in low for k in ("extreme", "super cyclonic", "red warning", "extremely severe")):
        return "extreme"
    if any(k in low for k in ("warning", "very severe", "severe cyclonic", "hurricane", "orange")):
        return "warning"
    if any(k in low for k in ("watch", "cyclone alert", "yellow", "cyclonic storm")):
        return "watch"
    if any(k in low for k in ("advisory", "depression", "outlook", "tropical storm")):
        return "advisory"
    return "info"


def safe_parse_datetime(value: str | None) -> datetime | None:
    """Parse arbitrary date/time string into a timezone-aware UTC datetime."""
    if not value:
        return None
    try:
        dt = dt_parser.parse(str(value).strip())
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def parse_bulletin_metrics(text: str) -> dict:
    """Extract structured cyclone metrics from unstructured bulletin text."""
    lat, lon = parse_lat_lon(text)
    return {
        "latitude": lat,
        "longitude": lon,
        "wind_kt": parse_wind_kt(text),
        "pressure_hpa": parse_pressure_hpa(text),
        "classification": detect_imd_classification(text),
        "severity": detect_severity(text),
    }


def extract_forecast_valid_lines(text: str, issued_at: datetime | None = None) -> list[dict]:
    """Parse NHC-style `FORECAST VALID DD/HHMMZ LAT LON ... MAX WIND XX KT` lines."""
    if not text:
        return []
    base = issued_at or datetime.now(timezone.utc)
    results: list[dict] = []
    for match in FORECAST_VALID_RE.finditer(text):
        day = int(match.group("day"))
        hour = int(match.group("hour"))
        minute = int(match.group("minute"))
        lat = float(match.group("lat"))
        if match.group("lat_dir").upper() == "S":
            lat = -lat
        lon = float(match.group("lon"))
        if match.group("lon_dir").upper() == "W":
            lon = -lon
        wind = float(match.group("wind")) if match.group("wind") else None

        year = base.year
        month = base.month
        if day < base.day - 15:
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1
        elif day > base.day + 15:
            if month == 1:
                year -= 1
                month = 12
            else:
                month -= 1
        try:
            valid_at = datetime(year, month, day, hour, minute, tzinfo=timezone.utc)
        except ValueError:
            continue
        lead_hours = int(round((valid_at - base).total_seconds() / 3600))
        if lead_hours < 0 or lead_hours > 168:
            continue
        results.append(
            {
                "valid_at": valid_at,
                "lead_hours": lead_hours,
                "latitude": round(lat, 2),
                "longitude": round(lon, 2),
                "wind_kt": wind,
            }
        )
    return results
