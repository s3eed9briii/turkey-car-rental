"""Cars belong to offices; only listed cars reach tourists (epic 2 story 1: R7, AD-7, AD-13)."""
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from rentals.booking import BookingUnavailable, create_reservation
from rentals.models import Car, Office
from rentals.samples import create_sample_office

from .helpers import book, FRI_4, SUN_6, PinnedTodayMixin, SampleCarsMixin, car_list_url


class FreshDatabaseTests(TestCase):
    def test_fresh_database_has_no_cars(self):
        # The v1 sample cars are deleted by migration 0011 (AD-13).
        self.assertEqual(Car.objects.count(), 0)

    def test_seed_demo_adds_a_demo_office_with_five_cars_and_photos_once(self):
        import shutil, tempfile
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        with self.settings(DEBUG=True, MEDIA_ROOT=media):
            call_command("seed_demo", stdout=StringIO())
            call_command("seed_demo", stdout=StringIO())
        office = Office.objects.get(email="demo-office@example.com")
        self.assertEqual(office.status, Office.Status.APPROVED)
        self.assertEqual(office.cars.count(), 5)
        # One free-licence photo per car, with its credit; running again adds none.
        for car in office.cars.all():
            self.assertEqual(car.photos.count(), 1, car.name)
            self.assertIn("via Wikimedia Commons", car.photos.get().credit)

    def test_seed_demo_refuses_on_the_live_site(self):
        from django.core.management import CommandError
        with self.settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("seed_demo")


class CarListPageTests(SampleCarsMixin, TestCase):
    def test_deposit_shows_thousands_separator(self):
        car = Car.objects.get(name="Toyota Corolla")
        self.assertEqual(car.deposit_display(), "5,000 TRY")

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

    def test_cars_appear_in_the_order_they_were_added(self):
        page = self.client.get(car_list_url()).content.decode()
        order = ["Toyota Corolla", "Renault Clio", "Hyundai i20", "Fiat Egea", "Dacia Duster"]
        positions = [page.index(name) for name in order]
        self.assertEqual(positions, sorted(positions))

    def test_every_card_names_its_office_and_permit(self):
        response = self.client.get(car_list_url())
        self.assertContains(response, "Bosphorus Rent · Beyoğlu (Taksim, Galata) · <span class=\"nowrap\">Permit TR-34-0001</span>", count=5)


class ListedCarsTests(PinnedTodayMixin, TestCase):
    """Only active cars of approved offices are listed and bookable (AD-7)."""

    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.open = create_sample_office(cars=[("Open Car", "Manual", 5, 1000, 1000, "F", "U", "I")])
        self.paused = create_sample_office(
            name="Paused Rent", email="paused@example.com", status=Office.Status.SUSPENDED,
            cars=[("Paused Car", "Manual", 5, 1000, 1000, "F", "U", "I")])
        self.applied = create_sample_office(
            name="New Rent", email="new@example.com", status=Office.Status.APPLIED,
            cars=[("Applied Car", "Manual", 5, 1000, 1000, "F", "U", "I")])
        self.removed = Car.objects.create(
            office=self.open, name="Removed Car", transmission="Manual", seats=5, daily_rate_try=1,
            deposit_try=1, fuel_policy="F", mileage_limit="U", included="I", status=Car.Status.REMOVED)

    def test_listed_is_only_active_cars_of_approved_offices(self):
        self.assertEqual([c.name for c in Car.objects.listed()], ["Open Car"])

    def test_car_list_hides_unlisted_cars(self):
        response = self.client.get(car_list_url())
        self.assertContains(response, "Open Car")
        for name in ("Paused Car", "Applied Car", "Removed Car"):
            self.assertNotContains(response, name)

    def test_booking_page_of_an_unlisted_car_is_404(self):
        query = f"?pickup_date={FRI_4}&return_date={SUN_6}"
        for name in ("Paused Car", "Removed Car"):
            car = Car.objects.get(name=name)
            self.assertEqual(self.client.get(reverse("reserve", args=[car.pk]) + query).status_code, 404)

    def test_create_reservation_refuses_an_unlisted_car(self):
        for name in ("Paused Car", "Removed Car"):
            with self.assertRaises(BookingUnavailable):
                book(Car.objects.get(name=name), FRI_4, SUN_6, "Anna", "anna@example.com")

    def test_office_home_lists_only_its_own_cars(self):
        user = User.objects.create_user("o@example.com", "o@example.com", "test-only-password")
        Office.objects.filter(pk=self.open.pk).update(user=user)
        self.client.force_login(user)
        response = self.client.get(reverse("office:home"))
        self.assertContains(response, "Open Car")
        self.assertContains(response, "Removed Car")  # the office still sees it, marked removed
        self.assertNotContains(response, "Paused Car")
        self.assertNotContains(response, "No cars yet.")


class DistrictSearchTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()
        create_sample_office(cars=[("Taksim Car", "Manual", 5, 1000, 1000, "F", "U", "I")])
        create_sample_office(name="Moda Rent", email="moda@example.com", district="kadikoy",
                             cars=[("Kadikoy Car", "Manual", 5, 1000, 1000, "F", "U", "I")])

    def test_a_district_shows_only_its_offices_cars(self):
        page = self.client.get(car_list_url() + "&district=kadikoy")
        self.assertContains(page, "Kadikoy Car")
        self.assertNotContains(page, "Taksim Car")
        self.assertContains(page, "Kadıköy")
        self.assertNotContains(page, "All of Istanbul</p>")

    def test_all_of_istanbul_shows_every_car(self):
        page = self.client.get(car_list_url())
        self.assertContains(page, "Kadikoy Car")
        self.assertContains(page, "Taksim Car")
        self.assertContains(page, "All of Istanbul")

    def test_an_empty_district_offers_all_of_istanbul(self):
        page = self.client.get(car_list_url() + "&district=sile")
        self.assertContains(page, "No cars in Şile for these dates yet.")
        self.assertContains(page, "See all of Istanbul")


class CarPageTests(PinnedTodayMixin, TestCase):
    """The car page (Figma 'Car page'): photos, specs, office, price bar."""

    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.car = create_sample_office().cars.get(name="Toyota Corolla")
        self.url = reverse("car_detail", args=[self.car.pk])

    @override_settings(GOOGLE_MAPS_EMBED_KEY="")
    def test_directions_link_but_no_google_map_without_a_key(self):
        page = self.client.get(reverse("car_detail", args=[self.car.pk]))
        self.assertContains(page, "https://www.google.com/maps/dir/?api=1&amp;destination=")
        self.assertNotContains(page, "maps/embed")
        self.assertNotContains(page, "Show on Google Maps")

    @override_settings(GOOGLE_MAPS_EMBED_KEY="test-key")
    def test_google_map_loads_only_on_tap(self):
        page = self.client.get(reverse("car_detail", args=[self.car.pk]))
        html = page.content.decode()
        self.assertIn("Show on Google Maps", html)
        # The iframe sits in a <template>: the browser loads nothing from Google until the tap.
        start = html.index('<template id="google-map">')
        self.assertIn("https://www.google.com/maps/embed/v1/place?key=test-key", html[start:html.index("</template>", start)])
        self.assertEqual(html.count("maps/embed"), 1)

    def test_without_dates_shows_the_daily_price_and_asks_for_dates(self):
        page = self.client.get(self.url)
        for text in ("<h1 class=\"car-title\">Toyota Corolla</h1>", "Gearbox", "Automatic", "Deposit", "5,000 TRY",
                     "Bosphorus Rent", "Rental permit TR-34-0001", "1,450 TRY", "Pick dates", "See the price"):
            self.assertContains(page, text)
        self.assertContains(page, 'id="map-points"')

    def test_with_dates_shows_the_total_and_rent_now(self):
        page = self.client.get(self.url + f"?pickup_date={FRI_4}&return_date={SUN_6}")
        self.assertContains(page, "2,900 TRY")
        self.assertContains(page, reverse("reserve", args=[self.car.pk]) + f"?pickup_date={FRI_4}&amp;return_date={SUN_6}")

    def test_with_dates_taken_says_so(self):
        from .helpers import book
        book(self.car, FRI_4, SUN_6)
        page = self.client.get(self.url + f"?pickup_date={FRI_4}&return_date={SUN_6}")
        self.assertContains(page, "Not available")
        self.assertContains(page, "Booked: Fri 4 Dec → Sun 6 Dec")  # which days exactly
        self.assertNotContains(page, ">Rent now</a>")

    def test_an_unlisted_car_is_404(self):
        Car.objects.filter(pk=self.car.pk).update(status=Car.Status.REMOVED)
        self.assertEqual(self.client.get(self.url).status_code, 404)


class BrandTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()
        create_sample_office()

    def test_home_shows_brands_with_counts(self):
        page = self.client.get("/")
        self.assertContains(page, "Brands")
        self.assertContains(page, 'href="/cars/?brand=Toyota"')  # straight to the cars, no dates needed
        self.assertContains(page, f'href="{reverse("brands")}">See all')
        brands = self.client.get(reverse("brands"))
        self.assertContains(brands, "Toyota")
        self.assertContains(brands, 'href="/cars/?brand=Toyota"')

    def test_brand_search_lists_only_that_brand(self):
        page = self.client.get(car_list_url() + "&brand=Toyota")
        self.assertContains(page, "Toyota Corolla")
        self.assertNotContains(page, "Renault Clio")
        self.assertContains(page, 'aria-label="Show all brands"')

    def test_search_keeps_the_brand(self):
        tomorrow = "2026-12-02"
        response = self.client.get("/", {"brand": "Toyota", "pickup_date": "2026-12-01", "return_date": tomorrow})
        self.assertIn("brand=Toyota", response["Location"])


class TodayStatusTests(PinnedTodayMixin, TestCase):
    """Without picking dates, a car says whether it's free today or when it's free again."""

    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.car = create_sample_office().cars.get(name="Toyota Corolla")

    def test_free_from_skips_back_to_back_bookings_and_blocks(self):
        from datetime import date
        from rentals.booking import add_block, free_from
        self.assertEqual(free_from(self.car, date(2026, 12, 1)), date(2026, 12, 1))
        book(self.car, date(2026, 12, 1), date(2026, 12, 3))
        add_block(self.car, date(2026, 12, 3), date(2026, 12, 4))
        self.assertEqual(free_from(self.car, date(2026, 12, 1)), date(2026, 12, 5))

    def test_home_and_car_page_show_rented_until(self):
        from datetime import date
        book(self.car, date(2026, 12, 1), date(2026, 12, 3))
        home = self.client.get(reverse("search"))
        self.assertContains(home, "Free from Thu 3 Dec")
        self.assertContains(home, "Available today")  # the other cars
        page = self.client.get(reverse("car_detail", args=[self.car.pk]))
        self.assertContains(page, "Free from Thu 3 Dec")
        browse = self.client.get(reverse("car_list"))
        self.assertContains(browse, "Free from Thu 3 Dec")
