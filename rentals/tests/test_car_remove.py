"""Epic 2 story 4: an office removes a car (R6, AD-14)."""
from django.test import TestCase
from django.urls import reverse

from rentals import offices
from rentals.booking import create_reservation
from rentals.models import Car
from rentals.samples import create_sample_office

from .helpers import FRI_4, SUN_6, PinnedTodayMixin, car_list_url
from .test_office_login import office_with_user

ONE_CAR = [("Opel Corsa", "Manual", 5, 1300, 4000, "F", "U", "I")]


class RemoveCarTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.office = office_with_user()
        self.car = Car.objects.create(office=self.office, name="Opel Corsa", transmission="Manual", seats=5,
                                      daily_rate_try=1300, deposit_try=4000, fuel_policy="F",
                                      mileage_limit="U", included="I")
        self.client.force_login(self.office.user)
        self.url = reverse("office:car_remove", args=[self.car.pk])

    def test_confirm_step_then_removed_and_gone_from_tourists(self):
        page = self.client.get(self.url)
        self.assertContains(page, "Remove Opel Corsa?")
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, Car.Status.ACTIVE)  # GET changes nothing
        response = self.client.post(self.url, follow=True)
        self.assertRedirects(response, reverse("office:cars"))
        self.assertContains(response, "Opel Corsa is removed.")
        self.car.refresh_from_db()
        self.assertEqual((self.car.status, self.car.removed_by), (Car.Status.REMOVED, Car.RemovedBy.OFFICE))
        self.assertIsNotNone(self.car.removed_at)
        self.assertNotContains(self.client.get(car_list_url()), "Opel Corsa")

    def test_car_with_a_future_booking_is_refused(self):
        create_reservation(self.car, FRI_4, SUN_6, "Anna", "anna@example.com")
        response = self.client.post(self.url, follow=True)
        self.assertContains(response, "This car has future bookings. Contact us to remove it.")
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, Car.Status.ACTIVE)

    def test_owner_removal_keeps_future_bookings(self):
        reservation = create_reservation(self.car, FRI_4, SUN_6, "Anna", "anna@example.com")
        self.assertTrue(offices.remove_car(self.car, by=Car.RemovedBy.OWNER, reason="Fake photos"))
        self.car.refresh_from_db()
        self.assertEqual((self.car.status, self.car.removed_reason), (Car.Status.REMOVED, "Fake photos"))
        reservation.refresh_from_db()  # still there (AD-3)

    def test_removed_car_is_read_only_and_cannot_be_removed_again(self):
        self.client.post(self.url)
        self.assertFalse(offices.remove_car(self.car, by=Car.RemovedBy.OFFICE))
        edit = self.client.get(reverse("office:car_edit", args=[self.car.pk]))
        self.assertContains(edit, "This car is removed.")
        self.assertNotContains(edit, "Remove this car")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_another_offices_car_is_404(self):
        other = create_sample_office(name="Galata Cars", email="g@example.com", cars=ONE_CAR)
        url = reverse("office:car_remove", args=[other.cars.get().pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(other.cars.get().status, Car.Status.ACTIVE)

    def test_a_booking_returned_today_no_longer_counts(self):
        from datetime import date
        from rentals.models import Reservation
        # Today is 1 Dec 2026 (PinnedTodayMixin).
        Reservation.objects.create(car=self.car, pickup_date=date(2026, 11, 28), return_date=date(2026, 12, 1),
                                   name="Ben", email="ben@example.com", total_try=1, total_usd=1)
        self.assertTrue(offices.remove_car(self.car, by=Car.RemovedBy.OFFICE))

    def test_a_booking_returned_tomorrow_still_counts(self):
        from datetime import date
        from rentals.models import Reservation
        Reservation.objects.create(car=self.car, pickup_date=date(2026, 11, 28), return_date=date(2026, 12, 2),
                                   name="Ben", email="ben@example.com", total_try=1, total_usd=1)
        with self.assertRaises(offices.OfficeError):
            offices.remove_car(self.car, by=Car.RemovedBy.OFFICE)

    def test_unknown_remover_is_refused(self):
        with self.assertRaises(ValueError):
            offices.remove_car(self.car, by="ofice")
