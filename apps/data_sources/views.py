"""Views for inspecting data sources, bulletins, sync logs, and triggering syncs."""

from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Bulletin, DataSource, SyncLog
from .services import (
    ensure_default_sources,
    sync_forecasts,
    sync_ibtracs_history,
    sync_imd_bulletins,
    sync_live_noaa_cyclones,
    sync_satellite_layers,
)


def _read_tail_log(max_lines: int = 40) -> str:
    log_path = Path(settings.SYNC_LOG_PATH)
    if not log_path.exists():
        return "No sync logs recorded yet."
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[-max_lines:])


def sources_index(request):
    ensure_default_sources()
    sources = DataSource.objects.all()
    logs = SyncLog.objects.select_related("source").all()[:25]
    bulletins = Bulletin.objects.select_related("source").all()[:20]
    return render(
        request,
        "data_sources/index.html",
        {
            "sources": sources,
            "logs": logs,
            "bulletins": bulletins,
            "sync_log_tail": _read_tail_log(),
            "active_page": "data_sources",
        },
    )


@require_POST
def trigger_sync(request):
    target = request.POST.get("target", "all")
    results = []
    if target in ("all", "satellite"):
        results.append(("NASA GIBS", sync_satellite_layers()))
    if target in ("all", "noaa"):
        results.append(("NOAA NHC", sync_live_noaa_cyclones()))
    if target in ("all", "imd"):
        results.append(("IMD/RSMC", sync_imd_bulletins()))
    if target in ("all", "ibtracs"):
        results.append(("NOAA IBTrACS", sync_ibtracs_history()))
    if target in ("all", "forecasts"):
        results.append(("Forecasts", sync_forecasts()))

    for label, res in results:
        level = messages.SUCCESS if res["status"] == "success" else messages.WARNING if res["status"] == "partial" else messages.ERROR
        messages.add_message(request, level, f"{label}: {res['message']}")
    return redirect(request.POST.get("next") or "data_sources:index")


@api_view(["GET"])
def sources_api(request):
    ensure_default_sources()
    sources = [
        {
            "slug": s.slug,
            "name": s.name,
            "type": s.source_type,
            "status": s.status,
            "records_synced": s.records_synced,
            "last_synced_at": s.last_synced_at.isoformat() if s.last_synced_at else None,
            "last_message": s.last_message,
            "base_url": s.base_url,
        }
        for s in DataSource.objects.all()
    ]
    bulletins = [
        {
            "title": b.title,
            "source": b.source.name,
            "basin": b.basin,
            "severity": b.severity,
            "summary": b.summary,
            "url": b.url,
            "published_at": b.published_at.isoformat() if b.published_at else None,
        }
        for b in Bulletin.objects.select_related("source").all()[:15]
    ]
    return Response({"sources": sources, "bulletins": bulletins})
