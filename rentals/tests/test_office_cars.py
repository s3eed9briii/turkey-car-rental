"""Epic 2 story 2: an office adds and edits a car (R5, R6, AD-4)."""
from django.test import TestCase
from django.urls import reverse

from rentals import offices
from rentals.models import Car, Office
from rentals.samples import create_sample_office

from .helpers import FRI_4, SUN_6, PinnedTodayMixin, car_list_url, error_under
from .test_office_login import office_with_user

NEW_CAR = {
    "name": "Opel Corsa", "transmission": "Manual", "seats": "5", "daily_rate_try": "1300",
    "deposit_try": "4000", "fuel_policy": "Full-to-full", "mileage_limit": "Unlimited",
    "included": "Basic insurance",
}


class AddEditCarTests(TestCase):
    def setUp(self):
        self.office = office_with_user()
        self.client.force_login(self.office.user)

    def test_office_adds_a_car_that_tourists_see_under_its_name(self):
        response = self.client.post(reverse("office:car_add"), NEW_CAR, follow=True)
        car = Car.objects.get()
        self.assertEqual(car.office, self.office)
        self.assertRedirects(response, reverse("office:car_edit", args=[car.pk]))
        self.assertContains(response, "Car saved.")
        tourist = self.client.get(car_list_url())
        self.assertContains(tourist, "Opel Corsa")
        self.assertContains(tourist, "Permit TR-34-0001")

    def test_office_cannot_set_another_office_through_the_form(self):
        other = create_sample_office(name="Galata Cars", email="g@example.com", cars=[])
        self.client.post(reverse("office:car_add"), {**NEW_CAR, "office": other.pk})
        self.assertEqual(Car.objects.get().office, self.office)

    def test_edit_changes_the_car(self):
        self.client.post(reverse("office:car_add"), NEW_CAR)
        car = Car.objects.get()
        self.client.post(reverse("office:car_edit", args=[car.pk]), {**NEW_CAR, "daily_rate_try": "1500"})
        car.refresh_from_db()
        self.assertEqual(car.daily_rate_try, 1500)

    def test_empty_form_shows_friendly_errors(self):
        response = self.client.post(reverse("office:car_add"), {})
        for field, message in (
            ("name", "Please enter the car&#x27;s name, e.g. Toyota Corolla"),
            ("transmission", "Please choose a transmission"),
            ("seats", "Please enter the number of seats"),
            ("daily_rate_try", "Please enter the daily price in TRY"),
            ("deposit_try", "Please enter the deposit in TRY (0 for none)"),
        ):
            self.assertContains(response, error_under(field, message), html=True)
        self.assertEqual(response.context["form"].first_error_field, "name")
        self.assertFalse(Car.objects.exists())

    def test_wrong_numbers_are_refused(self):
        response = self.client.post(reverse("office:car_add"),
                                    {**NEW_CAR, "seats": "0", "daily_rate_try": "-5", "transmission": "Boat"})
        self.assertContains(response, error_under("seats", "Please enter 1 to 9 seats"), html=True)
        self.assertContains(response, error_under("daily_rate_try", "Please enter a price above 0"), html=True)
        self.assertContains(response, error_under("transmission", "Please choose a transmission"), html=True)

    def test_another_offices_car_is_404(self):
        other = create_sample_office(name="Galata Cars", email="g@example.com")
        car = other.cars.first()
        self.assertEqual(self.client.get(reverse("office:car_edit", args=[car.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("office:car_edit", args=[car.pk]), NEW_CAR).status_code, 404)

    def test_cars_page_lists_own_cars_with_add_button(self):
        self.client.post(reverse("office:car_add"), NEW_CAR)
        response = self.client.get(reverse("office:cars"))
        self.assertContains(response, "Opel Corsa")
        self.assertContains(response, "Add a car")


class SuspendedOfficeCarTests(TestCase):
    def test_suspended_office_sees_cars_read_only(self):
        office = office_with_user()
        self.client.force_login(office.user)
        self.client.post(reverse("office:car_add"), NEW_CAR)
        car = Car.objects.get()
        offices.suspend(office)
        self.assertEqual(self.client.get(reverse("office:car_add")).status_code, 403)
        page = self.client.get(reverse("office:car_edit", args=[car.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "disabled")
        self.assertContains(page, "Your office is paused, so cars can&#x27;t be changed.")
        self.assertNotContains(page, "Save car")
        self.assertEqual(self.client.post(reverse("office:car_edit", args=[car.pk]), NEW_CAR).status_code, 403)
        self.assertNotContains(self.client.get(reverse("office:cars")), "Add a car")


class CarGoneWhileBookingTests(PinnedTodayMixin, TestCase):
    def test_booking_a_car_whose_office_was_paused_meanwhile_is_refused(self):
        from rentals.booking import CarNotListed, create_reservation
        from rentals.models import Reservation
        office = create_sample_office()
        car = office.cars.first()
        Office.objects.filter(pk=office.pk).update(status=Office.Status.SUSPENDED)
        with self.assertRaises(CarNotListed):
            create_reservation(car, FRI_4, SUN_6, "Anna", "anna@example.com")
        self.assertFalse(Reservation.objects.exists())

    def test_the_booking_page_says_so(self):
        from unittest import mock
        from rentals.booking import CarNotListed
        car = create_sample_office().cars.first()
        url = reverse("reserve", args=[car.pk]) + f"?pickup_date={FRI_4}&return_date={SUN_6}"
        with mock.patch("rentals.views.tourist.create_reservation", side_effect=CarNotListed):
            response = self.client.post(url, {"name": "Anna", "email": "anna@example.com"})
        self.assertContains(response, "This car is no longer available")


class MassAssignmentTests(TestCase):
    def test_status_cannot_be_set_through_the_form(self):
        office = office_with_user()
        self.client.force_login(office.user)
        self.client.post(reverse("office:car_add"), {**NEW_CAR, "status": "removed"})
        car = Car.objects.get()
        self.assertEqual(car.status, Car.Status.ACTIVE)
        self.client.post(reverse("office:car_edit", args=[car.pk]), {**NEW_CAR, "status": "removed"})
        car.refresh_from_db()
        self.assertEqual(car.status, Car.Status.ACTIVE)
