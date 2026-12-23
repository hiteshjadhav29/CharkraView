from datetime import datetime, timezone
from django.test import TestCase
from django.urls import reverse

from .models import Cyclone, CycloneTrackPoint


class CycloneModelAndViewTests(TestCase):
    def setUp(self):
        self.cyclone = Cyclone.objects.create(
            external_id="ibtracs:TEST2024NI01",
            name="Remal",
            basin="NI",
            season=2024,
            status="historical",
            classification="SCS",
            max_wind_kt=60.0,
            min_pressure_hpa=978.0,
            current_lat=22.4,
            current_lon=89.1,
            source_name="NOAA IBTrACS",
        )
        CycloneTrackPoint.objects.create(
            cyclone=self.cyclone,
            observed_at=datetime(2024, 5, 26, 12, 0, tzinfo=timezone.utc),
            latitude=21.2,
            longitude=89.3,
            wind_kt=60.0,
            pressure_hpa=978.0,
            classification="SCS",
        )

    def test_imd_category_and_kmh(self):
        self.assertEqual(self.cyclone.imd_category, "Severe Cyclonic Storm")
        self.assertEqual(self.cyclone.category_code, "SCS")
        self.assertAlmostEqual(self.cyclone.max_wind_kmh, 111.1, places=1)

    def test_list_and_detail_views(self):
        resp_list = self.client.get(reverse("cyclones:list"))
        self.assertEqual(resp_list.status_code, 200)
        self.assertContains(resp_list, "Remal")

        resp_detail = self.client.get(reverse("cyclones:detail", args=[self.cyclone.pk]))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "978")

    def test_api_endpoints(self):
        resp = self.client.get(reverse("cyclones:api_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["count"], 1)
