"""Epic 4 story 4: the owner removes a listing with a reason (R20, AD-3, AD-6)."""
from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from rentals.models import Car, Reservation
from rentals.samples import create_sample_office

from .helpers import FRI_4, SUN_6, PinnedTodayMixin, book, car_list_url


class OwnerRemovesListingTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")
        self.booking = book(self.car, FRI_4, SUN_6)
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(self.owner)
        self.url = reverse("admin:rentals_car_changelist")

    def test_asks_for_a_reason_first(self):
        page = self.client.post(self.url, {"action": "remove_listings", "_selected_action": [self.car.pk]})
        self.assertContains(page, "Reason (sent to the office)")
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, Car.Status.ACTIVE)

    def test_removes_keeps_bookings_and_emails_the_reason(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, {
                "action": "remove_listings", "_selected_action": [self.car.pk],
                "apply": "1", "reason": "Photos show a different car",
            }, follow=True)
        self.assertContains(response, "Removed 1.")
        self.car.refresh_from_db()
        self.assertEqual((self.car.status, self.car.removed_by, self.car.removed_reason),
                         (Car.Status.REMOVED, Car.RemovedBy.OWNER, "Photos show a different car"))
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Reservation.Status.CONFIRMED)  # stays valid
        self.assertNotContains(self.client.get(car_list_url()), "Toyota Corolla")
        email = next(m for m in mail.outbox if m.subject.startswith("Your car was removed"))
        self.assertEqual(email.to, ["bosphorus@example.com"])
        self.assertIn("Reason: Photos show a different car", email.body)

    def test_a_reason_is_required(self):
        page = self.client.post(self.url, {"action": "remove_listings", "_selected_action": [self.car.pk],
                                           "apply": "1", "reason": ""})
        self.assertContains(page, "This field is required")
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, Car.Status.ACTIVE)

    def test_staff_who_are_not_the_owner_cannot(self):
        from django.contrib.auth.models import Permission
        staff = User.objects.create_user("helper", "h@example.com", "test-only-password", is_staff=True)
        staff.user_permissions.add(*Permission.objects.filter(codename="view_car"))
        self.client.force_login(staff)
        self.assertNotContains(self.client.get(self.url), "remove_listings")
