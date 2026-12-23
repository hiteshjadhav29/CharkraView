"""Management command: sync official forecasts & generate baseline trajectory cones."""

from django.core.management.base import BaseCommand
from apps.data_sources.services import sync_forecasts


class Command(BaseCommand):
    help = "Sync official NOAA NHC forecasts and generate baseline trajectory projections."

    def handle(self, *args, **options):
        self.stdout.write("Syncing cyclone forecasts & trajectory projections...")
        result = sync_forecasts()
        style = (
            self.style.SUCCESS
            if result["status"] == "success"
            else self.style.WARNING
            if result["status"] == "partial"
            else self.style.ERROR
        )
        self.stdout.write(style(f"[{result['status'].upper()}] {result['message']}"))
