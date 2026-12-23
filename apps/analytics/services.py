"""Historical cyclone analytics aggregation services."""

from __future__ import annotations

from collections import Counter
from django.db.models import Avg, Count, Max, Min

from apps.cyclones.models import Cyclone, CycloneTrackPoint


def get_analytics_summary() -> dict:
    totals = Cyclone.objects.aggregate(
        total_storms=Count("id"),
        avg_wind=Avg("max_wind_kt"),
        max_wind=Max("max_wind_kt"),
        min_pres=Min("min_pressure_hpa"),
    )
    total_points = CycloneTrackPoint.objects.count()

    by_season = list(
        Cyclone.objects.values("season")
        .annotate(
            count=Count("id"),
            avg_wind=Avg("max_wind_kt"),
            max_wind=Max("max_wind_kt"),
        )
        .order_by("season")
    )
    for row in by_season:
        row["avg_wind"] = round(row["avg_wind"] or 0, 1)
        row["max_wind"] = round(row["max_wind"] or 0, 1)

    by_basin = list(
        Cyclone.objects.values("basin")
        .annotate(count=Count("id"), max_wind=Max("max_wind_kt"))
        .order_by("-count")
    )

    category_counter: Counter[str] = Counter()
    pressure_wind_pairs = []
    for c in Cyclone.objects.all():
        category_counter[c.category_code] += 1
        if c.max_wind_kt is not None and c.min_pressure_hpa is not None:
            pressure_wind_pairs.append(
                {
                    "name": f"{c.name} ({c.season})",
                    "basin": c.basin,
                    "wind_kt": c.max_wind_kt,
                    "pressure_hpa": c.min_pressure_hpa,
                    "color": c.severity_color,
                }
            )

    cat_order = ["D", "DD", "CS", "SCS", "VSCS", "ESCS", "SuCS"]
    by_category = [
        {"category": k, "count": category_counter.get(k, 0)}
        for k in cat_order
        if category_counter.get(k, 0) > 0
    ]
    for k, v in category_counter.items():
        if k not in cat_order:
            by_category.append({"category": k, "count": v})

    top_storms = list(
        Cyclone.objects.filter(max_wind_kt__isnull=False).order_by("-max_wind_kt")[:10]
    )

    return {
        "total_storms": totals["total_storms"] or 0,
        "total_points": total_points,
        "avg_wind_kt": round(totals["avg_wind"] or 0, 1),
        "max_wind_kt": round(totals["max_wind"] or 0, 1),
        "min_pressure_hpa": round(totals["min_pres"] or 0, 1) if totals["min_pres"] else None,
        "by_season": by_season,
        "by_basin": by_basin,
        "by_category": by_category,
        "pressure_wind_pairs": pressure_wind_pairs,
        "top_storms": top_storms,
    }
