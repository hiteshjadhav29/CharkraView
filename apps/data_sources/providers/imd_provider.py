"""India Meteorological Department (IMD) CAP RSS & RSMC New Delhi provider."""

from __future__ import annotations

import logging
import requests
from django.conf import settings

from apps.data_sources.parsers.imd_parser import parse_imd_cap_rss, parse_rsmc_html

logger = logging.getLogger("chakraview.sync")


class ImdProvider:
    """Fetches official IMD alerts (CAP RSS/XML) and RSMC New Delhi cyclone bulletins."""

    def __init__(self) -> None:
        cfg = settings.DATA_SOURCES
        self.cap_rss_url = cfg["IMD_CAP_RSS_URL"]
        self.rsmc_url = cfg["IMD_RSMC_URL"]
        self.timeout = cfg["TIMEOUT"]
        self.headers = {"User-Agent": cfg["USER_AGENT"]}

    def fetch_bulletins(self, limit: int = 25) -> tuple[list[dict], str]:
        bulletins: list[dict] = []
        notes: list[str] = []

        # 1. Official IMD Common Alerting Protocol (CAP) RSS/XML feed
        try:
            resp = requests.get(
                self.cap_rss_url,
                headers=self.headers,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            cap_items = parse_imd_cap_rss(resp.text, limit=limit)
            bulletins.extend(cap_items)
            notes.append(f"CAP RSS: {len(cap_items)} alert(s)")
        except Exception as exc:
            logger.warning("IMD CAP RSS fetch failed: %s", exc)
            notes.append(f"CAP RSS error: {exc}")

        # 2. RSMC New Delhi cyclone portal bulletin links
        try:
            resp = requests.get(
                self.rsmc_url,
                headers=self.headers,
                timeout=min(self.timeout, 15),
            )
            resp.raise_for_status()
            rsmc_items = parse_rsmc_html(resp.text, base_url=self.rsmc_url)
            bulletins.extend(rsmc_items)
            notes.append(f"RSMC New Delhi: {len(rsmc_items)} link(s)")
        except Exception as exc:
            logger.warning("IMD RSMC portal fetch failed: %s", exc)
            notes.append(f"RSMC portal unavailable: {exc}")

        msg = "IMD sync complete — " + "; ".join(notes)
        logger.info(msg)
        return bulletins, msg
