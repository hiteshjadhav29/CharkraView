"""Management command: sync real live & historical cyclones and bulletins."""

from django.core.management.base import BaseCommand
from apps.data_sources.services import (
    sync_ibtracs_history,
    sync_imd_bulletins,
    sync_live_noaa_cyclones,
)


class Command(BaseCommand):
    help = "Sync real cyclone data from NOAA NHC, NOAA IBTrACS v04r01, and IMD CAP/RSMC."

    def add_arguments(self, parser):
        parser.add_argument(
            "--min-ni-season",
            type=int,
            default=2019,
            help="Minimum season year for North Indian Ocean IBTrACS archive (default: 2019).",
        )
        parser.add_argument(
            "--skip-history",
            action="store_true",
            help="Skip downloading IBTrACS historical CSVs (only sync live NOAA + IMD).",
        )

    def handle(self, *args, **options):
        self.stdout.write("1/3 Syncing live NOAA NHC active storms & RSS bulletins...")
        r_noaa = sync_live_noaa_cyclones()
        self.stdout.write(f"    [{r_noaa['status'].upper()}] {r_noaa['message']}")

        self.stdout.write("2/3 Syncing IMD CAP RSS alerts & RSMC New Delhi bulletins...")
        r_imd = sync_imd_bulletins()
        self.stdout.write(f"    [{r_imd['status'].upper()}] {r_imd['message']}")

        if not options["skip_history"]:
            self.stdout.write("3/3 Streaming NOAA IBTrACS v04r01 historical best-track CSVs...")
            r_hist = sync_ibtracs_history(min_ni_season=options["min_ni_season"])
            self.stdout.write(f"    [{r_hist['status'].upper()}] {r_hist['message']}")
        else:
            self.stdout.write("3/3 Skipped IBTrACS historical sync (--skip-history).")

        self.stdout.write(self.style.SUCCESS("Cyclone sync finished."))
