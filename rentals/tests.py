from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Car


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
    def test_home_page_lists_every_car_with_its_four_terms(self):
        response = self.client.get(reverse("car_list"))
        self.assertEqual(response.status_code, 200)
        for car in Car.objects.all():
            self.assertContains(response, car.name)
            self.assertContains(response, f"Deposit: {car.deposit_display()}")
            self.assertContains(response, f"Fuel: {car.fuel_policy}")
            self.assertContains(response, f"Mileage: {car.mileage_limit}")
            self.assertContains(response, f"Included: {car.included}")

    def test_cars_appear_in_seed_order(self):
        response = self.client.get(reverse("car_list"))
        page = response.content.decode()
        # The order the seed migration adds them in, written out on purpose.
        seed_order = ["Toyota Corolla", "Renault Clio", "Hyundai i20", "Fiat Egea", "Dacia Duster"]
        positions = [page.index(name) for name in seed_order]
        self.assertEqual(positions, sorted(positions))


class BaseDesignTests(TestCase):
    """Story 3: every tourist page uses the Taxi Signal base design."""

    def test_car_list_uses_the_base_template(self):
        response = self.client.get(reverse("car_list"))
        self.assertTemplateUsed(response, "rentals/base.html")

    def test_header_has_wordmark_link_and_hidden_pixel_car(self):
        response = self.client.get(reverse("car_list"))
        # html=True compares parsed HTML, so attribute order or spacing doesn't matter,
        # and it proves the wordmark text sits inside the link.
        self.assertContains(
            response,
            '<a class="wordmark" href="/">'
            '<span class="car-mark" aria-hidden="true"><i></i></span>'
            "Istanbul Car Rental</a>",
            html=True,
        )

    def test_page_links_the_stylesheet_and_django_finds_it(self):
        response = self.client.get(reverse("car_list"))
        self.assertContains(response, 'href="/static/rentals/site.css"')
        self.assertIsNotNone(finders.find("rentals/site.css"))

    def test_stylesheet_defines_the_taxi_signal_colours(self):
        css_path = finders.find("rentals/site.css")
        self.assertIsNotNone(css_path, "rentals/site.css is missing")
        with open(css_path, encoding="utf-8") as css_file:
            css = css_file.read()
        for colour in ("#F4C400", "#1D1F22", "#F8F7F3"):
            self.assertIn(colour, css)
