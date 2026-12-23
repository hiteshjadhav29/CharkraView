"""Parsers for IMD (India Meteorological Department) CAP RSS XML & RSMC bulletins."""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

from .bulletin_parser import (
    detect_severity,
    parse_bulletin_metrics,
    safe_parse_datetime,
)

CYCLONE_KEYWORDS = (
    "cyclone",
    "cyclonic",
    "depression",
    "deep depression",
    "low pressure",
    "bay of bengal",
    "arabian sea",
    "storm surge",
    "squally",
    "gale",
    "rsmc",
    "wind warning",
    "heavy rain",
)


def parse_imd_cap_rss(xml_text: str, limit: int = 30) -> list[dict]:
    """Parse IMD Common Alerting Protocol (CAP) RSS/XML feed."""
    if not xml_text:
        return []
    items: list[dict] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    raw_items = root.findall(".//item")
    for elem in raw_items:
        title = (elem.findtext("title") or "").strip()
        desc = (elem.findtext("description") or "").strip()
        link = (elem.findtext("link") or "").strip()
        pub_date = (elem.findtext("pubDate") or "").strip()
        guid = (elem.findtext("guid") or "").strip()

        clean_desc = BeautifulSoup(desc, "html.parser").get_text(" ", strip=True)
        combined = f"{title} {clean_desc}"
        low = combined.lower()

        is_cyclone_related = any(k in low for k in CYCLONE_KEYWORDS)
        if not is_cyclone_related and len(items) >= 12:
            continue

        ext_raw = guid or link or f"{title}:{pub_date}"
        external_id = "imd-cap:" + hashlib.sha256(ext_raw.encode("utf-8")).hexdigest()[:24]
        metrics = parse_bulletin_metrics(combined)
        basin = "NI"
        if "arabian sea" in low:
            basin = "NI"
        elif "bay of bengal" in low:
            basin = "NI"

        items.append(
            {
                "external_id": external_id,
                "title": title[:290] or "IMD Weather Alert",
                "summary": clean_desc[:800],
                "raw_text": clean_desc[:4000],
                "url": link,
                "basin": basin,
                "severity": metrics["severity"] if is_cyclone_related else detect_severity(title),
                "published_at": safe_parse_datetime(pub_date),
                "parsed_data": {
                    **metrics,
                    "is_cyclone_related": is_cyclone_related,
                    "feed": "IMD CAP RSS",
                },
            }
        )
        if len(items) >= limit:
            break
    return items


def parse_rsmc_html(html_text: str, base_url: str = "https://rsmcnewdelhi.imd.gov.in/") -> list[dict]:
    """Extract cyclone bulletin links and headlines from RSMC New Delhi homepage."""
    if not html_text:
        return []
    soup = BeautifulSoup(html_text, "html.parser")
    results: list[dict] = []
    seen_links: set[str] = set()

    for anchor in soup.find_all("a", href=True):
        label = " ".join(anchor.get_text(" ", strip=True).split())
        href = anchor["href"].strip()
        if not label or len(label) < 8:
            continue
        low = f"{label} {href}".lower()
        if not any(
            k in low
            for k in ("cyclone", "bulletin", "depression", "outlook", "track", "advisory", "rsmc")
        ):
            continue
        if href.startswith("javascript:") or href.startswith("#"):
            continue
        if href.startswith("/"):
            url = base_url.rstrip("/") + href
        elif href.startswith("http"):
            url = href
        else:
            url = base_url.rstrip("/") + "/" + href.lstrip("/")

        if url in seen_links:
            continue
        seen_links.add(url)

        ext_id = "imd-rsmc:" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        metrics = parse_bulletin_metrics(label)
        results.append(
            {
                "external_id": ext_id,
                "title": label[:290],
                "summary": f"Official RSMC New Delhi bulletin link: {label}",
                "raw_text": label,
                "url": url,
                "basin": "NI",
                "severity": metrics["severity"],
                "published_at": None,
                "parsed_data": {**metrics, "feed": "IMD RSMC New Delhi"},
            }
        )
        if len(results) >= 15:
            break
    return results
