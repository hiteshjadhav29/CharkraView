"""NOAA National Hurricane Center (NHC) live cyclones and advisory provider."""

from __future__ import annotations

import logging
import requests
from django.conf import settings

from apps.data_sources.parsers.noaa_parser import (
    parse_nhc_current_storms,
    parse_nhc_forecast_advisory_text,
    parse_nhc_rss,
)

logger = logging.getLogger("chakraview.sync")


class NoaaNhcProvider:
    """Fetches real active tropical cyclones and bulletins from NOAA NHC."""

    def __init__(self) -> None:
        cfg = settings.DATA_SOURCES
        self.current_storms_url = cfg["NOAA_NHC_CURRENT_STORMS_URL"]
        self.rss_urls = {
            "AL": cfg["NOAA_NHC_RSS_AT_URL"],
            "EP": cfg["NOAA_NHC_RSS_EP_URL"],
            "CP": cfg["NOAA_NHC_RSS_CP_URL"],
        }
        self.timeout = cfg["TIMEOUT"]
        self.headers = {"User-Agent": cfg["USER_AGENT"]}

    def fetch_active_storms(self) -> tuple[list[dict], str]:
        """Fetch live active storms from CurrentStorms.json."""
        try:
            resp = requests.get(
                self.current_storms_url,
                headers=self.headers,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            payload = resp.json()
            storms = parse_nhc_current_storms(payload)
            msg = f"Fetched {len(storms)} active storm(s) from NOAA NHC CurrentStorms.json."
            logger.info(msg)
            return storms, msg
        except Exception as exc:
            msg = f"NOAA NHC CurrentStorms fetch failed: {exc}"
            logger.warning(msg)
            raise RuntimeError(msg) from exc

    def fetch_bulletins(self, limit_per_basin: int = 12) -> tuple[list[dict], str]:
        """Fetch NOAA NHC RSS XML advisories across AL, EP, and CP basins."""
        all_bulletins: list[dict] = []
        errors: list[str] = []
        for basin, url in self.rss_urls.items():
            try:
                resp = requests.get(url, headers=self.headers, timeout=self.timeout)
                resp.raise_for_status()
                items = parse_nhc_rss(resp.text, basin=basin, limit=limit_per_basin)
                all_bulletins.extend(items)
            except Exception as exc:
                errors.append(f"{basin}: {exc}")
                logger.warning("NOAA NHC RSS (%s) failed: %s", basin, exc)

        msg = f"Fetched {len(all_bulletins)} NOAA NHC RSS bulletin(s)."
        if errors:
            msg += " Partial errors: " + "; ".join(errors)
        logger.info(msg)
        return all_bulletins, msg

    def fetch_forecast_points_from_url(self, url: str, issued_at=None) -> list[dict]:
        """Fetch and parse NHC Forecast/Advisory text product if URL is available."""
        if not url:
            return []
        try:
            resp = requests.get(url, headers=self.headers, timeout=self.timeout)
            resp.raise_for_status()
            return parse_nhc_forecast_advisory_text(resp.text, issued_at=issued_at)
        except Exception as exc:
            logger.warning("NOAA advisory parse failed for %s: %s", url, exc)
            return []
