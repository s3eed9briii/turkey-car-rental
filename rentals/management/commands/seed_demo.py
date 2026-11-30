"""manage.py seed_demo: a demo office with five cars and their photos, for your PC only.

The photos are free-licence pictures from Wikimedia Commons (rentals/demo_photos, credits.json);
each keeps its credit line, shown under it on the car page. Run again to add photos to demo
cars that have none (e.g. an older demo office).
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError

from rentals import photos
from rentals.models import Car, Office
from rentals.samples import create_sample_office

DEMO_EMAIL = "demo-office@example.com"
PHOTO_DIR = Path(__file__).resolve().parents[2] / "demo_photos"


def add_demo_photos():
    """Give each demo car without photos its picture; returns how many were added."""
    credits = json.loads((PHOTO_DIR / "credits.json").read_text(encoding="utf-8"))
    added = 0
    for car in Car.objects.filter(name__in=credits, photos__isnull=True).select_related("office"):
        info = credits[car.name]
        upload = SimpleUploadedFile(info["file"], (PHOTO_DIR / info["file"]).read_bytes(), "image/jpeg")
        photos.save_photo(car, upload, credit=info["credit"])
        added += 1
    return added


class Command(BaseCommand):
    help = "Add a demo office with five sample cars and photos to the local database (DEBUG only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is for your PC only; the live site gets real offices.")
        if Office.objects.filter(email=DEMO_EMAIL).exists():
            self.stdout.write("The demo office is already there.")
        else:
            office = create_sample_office(name="Demo Office", email=DEMO_EMAIL, permit_number="DEMO-0001")
            self.stdout.write(self.style.SUCCESS(f"Added {office.name} with {office.cars.count()} cars."))
        added = add_demo_photos()
        self.stdout.write(self.style.SUCCESS(f"Added {added} demo photo{'s' if added != 1 else ''}."))
