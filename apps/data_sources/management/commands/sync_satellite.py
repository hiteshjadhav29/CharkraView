"""Management command: sync real NASA GIBS satellite imagery layers."""

from django.core.management.base import BaseCommand
from apps.data_sources.services import sync_satellite_layers


class Command(BaseCommand):
    help = "Verify and sync NASA EOSDIS GIBS satellite imagery layer metadata."

    def handle(self, *args, **options):
        self.stdout.write("Syncing NASA GIBS satellite imagery layers...")
        result = sync_satellite_layers()
        style = (
            self.style.SUCCESS
            if result["status"] == "success"
            else self.style.WARNING
            if result["status"] == "partial"
            else self.style.ERROR
        )
        self.stdout.write(style(f"[{result['status'].upper()}] {result['message']}"))
