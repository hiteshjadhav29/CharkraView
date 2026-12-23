from datetime import datetime, timedelta, timezone
from django.test import TestCase
from django.urls import reverse

from apps.cyclones.models import Cyclone, CycloneTrackPoint
from apps.data_sources.parsers.bulletin_parser import parse_bulletin_metrics
from apps.data_sources.services import _generate_persistence_forecast
from .models import Forecast


class ForecastTests(TestCase):
    def setUp(self):
        self.cyclone = Cyclone.objects.create(
            external_id="ibtracs:TESTFC2024",
            name="Dana",
            basin="NI",
            season=2024,
            status="historical",
            max_wind_kt=55.0,
            min_pressure_hpa=984.0,
            current_lat=20.1,
            current_lon=87.4,
        )
        base = datetime(2024, 10, 24, 0, 0, tzinfo=timezone.utc)
        coords = [(17.8, 89.2, 40), (18.6, 88.5, 48), (19.4, 87.9, 55), (20.1, 87.4, 55)]
        for i, (lat, lon, wind) in enumerate(coords):
            CycloneTrackPoint.objects.create(
                cyclone=self.cyclone,
                observed_at=base + timedelta(hours=6 * i),
                latitude=lat,
                longitude=lon,
                wind_kt=wind,
                pressure_hpa=995 - i * 4,
            )

    def test_persistence_forecast_generates_cone(self):
        fc = _generate_persistence_forecast(self.cyclone)
        self.assertIsNotNone(fc)
        self.assertEqual(Forecast.objects.count(), 1)
        self.assertEqual(fc.points.count(), 6)  # +0h, +12h, +24h, +36h, +48h, +72h
        self.assertEqual(fc.cone_geojson["geometry"]["type"], "Polygon")

    def test_bulletin_parser_extracts_metrics(self):
        sample = (
            "Severe Cyclonic Storm Dana centered near 20.1N 87.4E "
            "with maximum sustained wind of 55 knots and central pressure 984 hPa."
        )
        metrics = parse_bulletin_metrics(sample)
        self.assertEqual(metrics["latitude"], 20.1)
        self.assertEqual(metrics["longitude"], 87.4)
        self.assertEqual(metrics["wind_kt"], 55.0)
        self.assertEqual(metrics["pressure_hpa"], 984.0)
        self.assertEqual(metrics["classification"], "SCS")

    def test_forecasts_page(self):
        _generate_persistence_forecast(self.cyclone)
        resp = self.client.get(reverse("forecasts:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Dana")
