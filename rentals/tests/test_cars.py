"""Story 1: the sample cars and the car list's term rows."""
from django.core.management import call_command
from django.test import TestCase

from rentals.models import Car

from .helpers import car_list_url


class SampleCarsTests(TestCase):
    """The test database is built by running all migrations, so the seed runs too."""

    def test_fresh_database_has_exactly_five_cars(self):
        self.assertEqual(Car.objects.count(), 5)

    def test_running_migrate_again_does_not_add_cars(self):
        call_command("migrate", verbosity=0)
        self.assertEqual(Car.objects.count(), 5)

    def test_deposit_shows_thousands_separator(self):
        car = Car.objects.get(name="Toyota Corolla")
        self.assertEqual(car.deposit_display(), "5,000 TRY")


class CarListPageTests(TestCase):
    def test_car_list_shows_every_car_with_its_four_terms(self):
        response = self.client.get(car_list_url())
        self.assertEqual(response.status_code, 200)
        page = response.content.decode()
        for car in Car.objects.all():
            self.assertContains(response, car.name)
            # This car's own card holds its four terms as term/value rows.
            card = page[page.index(f"<h2>{car.name}</h2>"):]
            card = card[: card.index("</dl>")]
            for term, value in (
                ("Deposit", car.deposit_display()),
                ("Fuel", car.fuel_policy),
                ("Mileage", car.mileage_limit),
                ("Included", car.included),
            ):
                self.assertIn(f"<dt>{term}</dt><dd>{value}</dd>", card)

    def test_cars_appear_in_seed_order(self):
        response = self.client.get(car_list_url())
        page = response.content.decode()
        # The order the seed migration adds them in, written out on purpose.
        seed_order = ["Toyota Corolla", "Renault Clio", "Hyundai i20", "Fiat Egea", "Dacia Duster"]
        positions = [page.index(name) for name in seed_order]
        self.assertEqual(positions, sorted(positions))
