"""Epic 4 story 2: an office sees its bookings (R18, AD-4)."""
from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from rentals import offices
from rentals.models import Car, Office, Reservation
from rentals.samples import create_sample_office

from .helpers import FRI_4, MON_7, SAT_5, SUN_6, PinnedTodayMixin, book


class OfficeBookingsTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.office = create_sample_office()
        self.user = User.objects.create_user("bosphorus@example.com", "bosphorus@example.com", "test-only-password")
        Office.objects.filter(pk=self.office.pk).update(user=self.user)
        self.other = create_sample_office(name="Galata Cars", email="galata@example.com")
        self.client.force_login(self.user)

    def test_home_lists_upcoming_bookings_soonest_first_with_status(self):
        book(Car.objects.get(name="Renault Clio", office=self.office), SAT_5, MON_7, "Ben", "ben@example.com")
        book(Car.objects.get(name="Toyota Corolla", office=self.office), FRI_4, SUN_6, "Anna", "anna@example.com")
        page = self.client.get(reverse("office:home")).content.decode()
        self.assertLess(page.index("Anna"), page.index("Ben"))
        self.assertIn("Confirmed", page)
        self.assertIn("2,900 TRY", page)
        self.assertNotIn("No bookings yet.", page)

    def test_never_another_offices_bookings(self):
        book(Car.objects.get(name="Toyota Corolla", office=self.other), FRI_4, SUN_6, "Zed", "zed@example.com")
        for url in (reverse("office:home"), reverse("office:bookings")):
            self.assertNotContains(self.client.get(url), "zed@example.com")

    def test_all_bookings_page_splits_upcoming_and_past_and_shows_cancelled(self):
        car = Car.objects.get(name="Toyota Corolla", office=self.office)
        old = book(car, FRI_4, SUN_6, "Old", "old@example.com")
        Reservation.objects.filter(pk=old.pk).update(pickup_date=date(2026, 11, 20), return_date=date(2026, 11, 22))
        gone = book(car, SAT_5, MON_7, "Gone", "gone@example.com")
        Reservation.objects.filter(pk=gone.pk).update(status=Reservation.Status.CANCELLED)
        page = self.client.get(reverse("office:bookings")).content.decode()
        self.assertLess(page.index("Gone"), page.index("Past"))
        self.assertLess(page.index("Past"), page.index("Old"))
        self.assertIn("Cancelled", page)

    def test_a_suspended_office_still_sees_its_bookings(self):
        book(Car.objects.get(name="Toyota Corolla", office=self.office), FRI_4, SUN_6, "Anna", "anna@example.com")
        offices.suspend(self.office)
        page = self.client.get(reverse("office:bookings"))
        self.assertContains(page, "anna@example.com")
        self.assertContains(page, "Your office is paused.")

    def test_bookings_show_the_snapshot_not_the_current_car(self):
        car = Car.objects.get(name="Toyota Corolla", office=self.office)
        book(car, FRI_4, SUN_6)
        Car.objects.filter(pk=car.pk).update(name="Renamed Car")
        self.assertContains(self.client.get(reverse("office:bookings")), "Toyota Corolla")
