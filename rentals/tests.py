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


# ---- Story 2: the booking rule and prices ----
import threading
import time
from datetime import date
from decimal import Decimal
from unittest import mock

from django.db import connection
from django.test import TransactionTestCase, override_settings

from . import booking
from .booking import BookingUnavailable, create_reservation
from .models import Reservation
from .pricing import rental_days, trip_total_try, try_to_usd

FRI_4 = date(2026, 12, 4)
SAT_5 = date(2026, 12, 5)
SUN_6 = date(2026, 12, 6)
MON_7 = date(2026, 12, 7)
TUE_8 = date(2026, 12, 8)


@override_settings(TRY_PER_USD=Decimal("43"))
class PricingTests(TestCase):
    def test_rental_days_counts_days_between_pickup_and_return(self):
        # Mon 7 Dec -> Thu 10 Dec is 3 days.
        self.assertEqual(rental_days(MON_7, date(2026, 12, 10)), 3)

    def test_trip_total_is_daily_rate_times_days(self):
        corolla = Car.objects.get(name="Toyota Corolla")  # 1,450 TRY a day
        self.assertEqual(trip_total_try(corolla, FRI_4, SUN_6), 2900)

    def test_usd_is_whole_dollars_rounded_half_up(self):
        self.assertEqual(try_to_usd(1450), 34)  # 33.72 -> 34
        self.assertEqual(try_to_usd(2900), 67)  # 67.44 -> 67
        with override_settings(TRY_PER_USD=Decimal("2")):
            self.assertEqual(try_to_usd(21), 11)  # exactly 10.5 -> 11

    @override_settings(TRY_PER_USD=Decimal("50"))
    def test_usd_uses_the_rate_setting(self):
        self.assertEqual(try_to_usd(1000), 20)


@override_settings(TRY_PER_USD=Decimal("43"))
class BookingRuleTests(TestCase):
    def setUp(self):
        self.corolla = Car.objects.get(name="Toyota Corolla")
        self.clio = Car.objects.get(name="Renault Clio")

    def book(self, car, pickup, return_date):
        return create_reservation(car, pickup, return_date, "Anna", "anna@example.com")

    def test_free_car_is_saved_with_its_totals(self):
        reservation = self.book(self.corolla, FRI_4, SUN_6)
        self.assertEqual(reservation.total_try, 2900)
        self.assertEqual(reservation.total_usd, 67)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_overlapping_booking_is_refused_and_nothing_saved(self):
        self.book(self.corolla, FRI_4, SUN_6)
        with self.assertRaises(BookingUnavailable):
            self.book(self.corolla, SAT_5, MON_7)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_booking_inside_another_is_refused(self):
        self.book(self.corolla, FRI_4, TUE_8)
        with self.assertRaises(BookingUnavailable):
            self.book(self.corolla, SAT_5, SUN_6)

    def test_back_to_back_booking_is_allowed(self):
        self.book(self.corolla, FRI_4, SUN_6)
        self.book(self.corolla, SUN_6, TUE_8)  # starts on the other's return day
        self.assertEqual(Reservation.objects.count(), 2)

    def test_same_dates_on_another_car_are_allowed(self):
        self.book(self.corolla, FRI_4, SUN_6)
        self.book(self.clio, FRI_4, SUN_6)
        self.assertEqual(Reservation.objects.count(), 2)

    def test_return_on_or_before_pickup_is_refused(self):
        for return_date in (FRI_4, date(2026, 12, 3)):
            with self.assertRaises(ValueError):
                self.book(self.corolla, FRI_4, return_date)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_rate_change_leaves_saved_totals_unchanged(self):
        reservation = self.book(self.corolla, FRI_4, SUN_6)
        with override_settings(TRY_PER_USD=Decimal("50")):
            reservation.refresh_from_db()
            self.assertEqual(reservation.total_try, 2900)  # still the price Anna saw
            self.assertEqual(reservation.total_usd, 67)
            self.assertEqual(try_to_usd(2900), 58)  # new quotes use the new rate


@override_settings(TRY_PER_USD=Decimal("43"))
class SimultaneousBookingTests(TransactionTestCase):
    """Two people book the same car for the same dates at the same moment."""

    # TransactionTestCase empties tables after each test; this puts the seeded cars back.
    serialized_rollback = True

    def test_only_one_of_two_simultaneous_bookings_is_saved(self):
        corolla = Car.objects.get(name="Toyota Corolla")
        start_together = threading.Barrier(2)
        results = []
        real_try_to_usd = booking.try_to_usd

        def slow_try_to_usd(amount):
            # Widen the gap between "check" and "save", where a race would happen.
            time.sleep(0.3)
            return real_try_to_usd(amount)

        def tourist(name):
            try:
                start_together.wait()
                create_reservation(corolla, FRI_4, SUN_6, name, f"{name}@example.com")
                results.append("saved")
            except BookingUnavailable:
                results.append("refused")
            except Exception as error:  # e.g. "database is locked": show it in the failure
                results.append(f"error: {error!r}")
            finally:
                connection.close()  # each thread has its own database connection

        with mock.patch.object(booking, "try_to_usd", slow_try_to_usd):
            threads = [threading.Thread(target=tourist, args=(n,)) for n in ("anna", "ben")]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

        self.assertEqual(sorted(results), ["refused", "saved"])
        self.assertEqual(Reservation.objects.count(), 1)
