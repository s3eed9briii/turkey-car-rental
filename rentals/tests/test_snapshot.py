"""Epic 3 story 1: a booking stores what the tourist saw; the confirmation shows the office (R11, R14, AD-8, AD-9)."""
from django.test import TestCase
from django.urls import reverse

from rentals.booking import PriceChanged, create_reservation
from rentals.models import Car, Reservation
from rentals.samples import create_sample_office

from .helpers import FRI_4, SUN_6, PinnedTodayMixin, book

URL_DATES = "?pickup_date=2026-12-04&return_date=2026-12-06"


class SnapshotTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.office = create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")

    def test_booking_copies_car_terms_and_office(self):
        r = book(self.car, FRI_4, SUN_6)
        self.assertEqual((r.car_name, r.transmission, r.deposit_try), ("Toyota Corolla", "Automatic", 5000))
        self.assertEqual((r.fuel_policy, r.mileage_limit, r.included), ("Full-to-full", "Unlimited", "Basic insurance"))
        self.assertEqual((r.office_name, r.office_phone), ("Bosphorus Rent", "+90 212 555 0101"))
        self.assertEqual(r.status, Reservation.Status.CONFIRMED)
        self.assertGreaterEqual(len(r.cancel_token), 40)

    def test_later_office_edits_do_not_change_the_booking(self):
        r = book(self.car, FRI_4, SUN_6)
        Car.objects.filter(pk=self.car.pk).update(name="Renamed", daily_rate_try=9999, fuel_policy="Same-to-same")
        type(self.office).objects.filter(pk=self.office.pk).update(phone="000")
        r.refresh_from_db()
        self.assertEqual((r.car_name, r.total_try, r.fuel_policy, r.office_phone),
                         ("Toyota Corolla", 2900, "Full-to-full", "+90 212 555 0101"))

    def test_each_booking_gets_its_own_token(self):
        a = book(self.car, FRI_4, SUN_6)
        b = book(Car.objects.get(name="Renault Clio"), FRI_4, SUN_6)
        self.assertNotEqual(a.cancel_token, b.cancel_token)

    def test_a_changed_price_is_refused(self):
        with self.assertRaisesMessage(PriceChanged, "The price changed; please check it again."):
            create_reservation(self.car, FRI_4, SUN_6, "Anna", "a@example.com", shown_total_try=2000)
        self.assertFalse(Reservation.objects.exists())

    def test_booking_page_shows_the_new_price_after_a_change(self):
        url = reverse("reserve", args=[self.car.pk]) + URL_DATES
        Car.objects.filter(pk=self.car.pk).update(daily_rate_try=1500)  # changed after the page loaded
        response = self.client.post(url, {"name": "Anna", "email": "a@example.com", "shown_total_try": "2900"})
        self.assertContains(response, "The price changed; please check it again.")
        self.assertContains(response, "3,000 TRY")
        self.assertContains(response, 'name="shown_total_try" value="3000"')
        self.assertContains(response, 'value="Anna"')  # details kept
        self.assertFalse(Reservation.objects.exists())
        again = self.client.post(url, {"name": "Anna", "email": "a@example.com", "shown_total_try": "3000"})
        self.assertRedirects(again, reverse("confirmation"))

    def test_a_missing_total_counts_as_changed(self):
        url = reverse("reserve", args=[self.car.pk]) + URL_DATES
        response = self.client.post(url, {"name": "Anna", "email": "a@example.com"})
        self.assertContains(response, "The price changed; please check it again.")

    def test_confirmation_shows_where_to_collect_the_car(self):
        url = reverse("reserve", args=[self.car.pk]) + URL_DATES
        page = self.client.post(url, {"name": "Anna", "email": "a@example.com", "shown_total_try": "2900"}, follow=True)
        self.assertContains(page, "Bosphorus Rent")
        self.assertContains(page, "Istiklal Cd. 1, Beyoglu, Istanbul")
        self.assertContains(page, 'href="tel:+90 212 555 0101"')
        self.assertContains(page, "Full-to-full")

    def test_a_cancelled_booking_frees_its_dates(self):
        from rentals.booking import is_available
        r = book(self.car, FRI_4, SUN_6)
        Reservation.objects.filter(pk=r.pk).update(status=Reservation.Status.CANCELLED)
        self.assertTrue(is_available(self.car, FRI_4, SUN_6))
