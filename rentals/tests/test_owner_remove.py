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


class EpicFourSweepTests(PinnedTodayMixin, TestCase):
    """Story 4.5: fixes found by the epic review, and the epic end to end."""

    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        self.office = create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")

    def test_owner_cancel_replies_go_to_the_owner_on_both_emails(self):
        from rentals.booking import cancel_reservation
        r = book(self.car, FRI_4, SUN_6)
        with self.settings(OWNER_EMAIL="saeed@example.com"), self.captureOnCommitCallbacks(execute=True):
            cancel_reservation(r, by=Reservation.CancelledBy.OWNER)
        self.assertEqual({m.reply_to[0] for m in mail.outbox}, {"saeed@example.com"})

    def test_owner_cannot_cancel_a_booking_already_over(self):
        from datetime import date
        r = book(self.car, FRI_4, SUN_6)
        Reservation.objects.filter(pk=r.pk).update(pickup_date=date(2026, 11, 20), return_date=date(2026, 11, 22))
        self.client.force_login(self.owner)
        response = self.client.post(reverse("admin:rentals_reservation_changelist"),
                                    {"action": "cancel_bookings", "_selected_action": [r.pk]}, follow=True)
        self.assertContains(response, "Skipped 1 already over.")
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.Status.CONFIRMED)

    def test_office_home_shows_only_bookings_still_going_ahead(self):
        from rentals.booking import cancel_reservation
        user = User.objects.create_user("bosphorus@example.com", "bosphorus@example.com", "test-only-password")
        type(self.office).objects.filter(pk=self.office.pk).update(user=user)
        cancel_reservation(book(self.car, FRI_4, SUN_6, "Gone", "gone@example.com"), by=Reservation.CancelledBy.TOURIST)
        self.client.force_login(user)
        self.assertNotContains(self.client.get(reverse("office:home")), "gone@example.com")
        self.assertContains(self.client.get(reverse("office:bookings")), "gone@example.com")

    def test_book_cancel_and_office_sees_it_end_to_end(self):
        dates = "?pickup_date=2026-12-04&return_date=2026-12-06"
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("reserve", args=[self.car.pk]) + dates,
                             {"name": "Anna", "email": "anna@example.com", "shown_total_try": "2900"})
        token = Reservation.objects.get().cancel_token
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("booking_cancel", args=[token]))
        self.assertEqual(len(mail.outbox), 4)  # booked x2, cancelled x2
        self.assertNotContains(self.client.get(reverse("car_list") + dates), "Not available for these dates")
        self.client.force_login(self.owner)
        listing = self.client.get(reverse("admin:rentals_reservation_changelist"), {"q": "anna@example.com"})
        self.assertContains(listing, "Cancelled")
