"""manage.py seed_demo: a demo office with five cars, for your PC only."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from rentals.models import Office
from rentals.samples import create_sample_office

DEMO_EMAIL = "demo-office@example.com"


class Command(BaseCommand):
    help = "Add a demo office with five sample cars to the local database (DEBUG only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is for your PC only; the live site gets real offices.")
        if Office.objects.filter(email=DEMO_EMAIL).exists():
            self.stdout.write("The demo office is already there.")
            return
        office = create_sample_office(name="Demo Office", email=DEMO_EMAIL, permit_number="DEMO-0001")
        self.stdout.write(self.style.SUCCESS(f"Added {office.name} with {office.cars.count()} cars."))
