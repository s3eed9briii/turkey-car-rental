"""Story 2: prices, the overlap rule and simultaneous bookings."""
import threading
import time
from datetime import date
from decimal import Decimal
from unittest import mock

from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings

from rentals import booking
from rentals.booking import BookingUnavailable, create_reservation
from rentals.models import Car, Reservation
from rentals.pricing import rental_days, trip_total_try, try_to_usd

from .helpers import FRI_4, MON_7, SAT_5, SUN_6, TUE_8, SampleCarsMixin


@override_settings(TRY_PER_USD=Decimal("43"))
class PricingTests(SampleCarsMixin, TestCase):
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
class BookingRuleTests(SampleCarsMixin, TestCase):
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

    def test_only_one_of_two_simultaneous_bookings_is_saved(self):
        # TransactionTestCase empties every table after each test, so build the cars here.
        from rentals.samples import create_sample_office
        create_sample_office()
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
