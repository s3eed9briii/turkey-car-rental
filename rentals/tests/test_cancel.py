"""Epic 4 story 1: a tourist cancels through the private link (R15, R16, R17, AD-3, AD-9)."""
from datetime import date
from unittest import mock

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from rentals.booking import TooLateToCancel, cancel_reservation, is_available
from rentals.models import Car, Reservation
from rentals.samples import create_sample_office

from .helpers import FRI_4, SUN_6, PinnedTodayMixin, book

TOURIST = Reservation.CancelledBy.TOURIST


def on(day):
    """Pretend today (Istanbul) is `day`."""
    return mock.patch("django.utils.timezone.localdate", return_value=day)


class CancelTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # today is 1 Dec 2026; pickup Fri 4 Dec, so the last cancel day is Thu 3 Dec
        create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")
        self.r = book(self.car, FRI_4, SUN_6, "Anna", "anna@example.com")
        self.page = reverse("booking", args=[self.r.cancel_token])
        self.cancel = reverse("booking_cancel", args=[self.r.cancel_token])

    def test_cancel_with_a_confirm_step_frees_the_dates_and_emails_both(self):
        confirm = self.client.get(self.cancel)
        self.assertContains(confirm, "Cancel your booking")
        self.assertEqual(Reservation.objects.get().status, Reservation.Status.CONFIRMED)  # GET changes nothing
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.cancel, follow=True)
        self.assertRedirects(response, self.page)
        self.assertContains(response, "Your booking is cancelled.")
        r = Reservation.objects.get()
        self.assertEqual((r.status, r.cancelled_by), (Reservation.Status.CANCELLED, TOURIST))
        self.assertTrue(is_available(self.car, FRI_4, SUN_6))
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["anna@example.com", "bosphorus@example.com"])
        self.assertNotContains(response, "Cancel booking</a>")

    def test_cancelling_twice_changes_nothing_and_sends_nothing_more(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.assertTrue(cancel_reservation(self.r, by=TOURIST))
            self.assertFalse(cancel_reservation(self.r, by=TOURIST))
        self.assertEqual(len(mail.outbox), 2)

    def test_the_day_before_pickup_is_still_allowed(self):
        with on(date(2026, 12, 3)), self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.cancel)
        self.assertEqual(Reservation.objects.get().status, Reservation.Status.CANCELLED)
        self.assertEqual(len(mail.outbox), 2)

    def test_on_the_pickup_day_it_refuses_and_shows_the_phone(self):
        with on(date(2026, 12, 4)):
            with self.assertRaises(TooLateToCancel):
                cancel_reservation(self.r, by=TOURIST)
            page = self.client.post(self.cancel, follow=True)
        self.assertContains(page, "Online cancellation ended. Please call the office:")
        self.assertContains(page, "+90 212 555 0101")
        self.assertNotContains(page, "Cancel booking</a>")
        self.assertEqual(Reservation.objects.get().status, Reservation.Status.CONFIRMED)
        self.assertEqual(mail.outbox, [])

    def test_the_owner_can_cancel_on_the_pickup_day(self):
        with on(date(2026, 12, 4)), self.captureOnCommitCallbacks(execute=True):
            self.assertTrue(cancel_reservation(self.r, by=Reservation.CancelledBy.OWNER))
        self.assertIn("by Istanbul Car Rental", mail.outbox[0].body)

    def test_page_says_until_when_it_is_free(self):
        self.assertContains(self.client.get(self.page), "Free cancellation until the end of Thursday 3 December")

    def test_a_wrong_token_cannot_cancel(self):
        self.assertEqual(self.client.post(reverse("booking_cancel", args=["nope"])).status_code, 404)
        self.assertEqual(Reservation.objects.get().status, Reservation.Status.CONFIRMED)

    def test_confirm_page_on_the_pickup_day_goes_back_to_the_booking(self):
        with on(date(2026, 12, 4)):
            self.assertRedirects(self.client.get(self.cancel), self.page)

    def test_posting_again_after_a_cancel_shows_no_new_success(self):
        cancel_reservation(self.r, by=TOURIST)
        page = self.client.post(self.cancel, follow=True)
        self.assertNotContains(page, "Your booking is cancelled.")
        self.assertContains(page, "This booking is cancelled.")

    def test_owner_cancel_email_replies_go_to_the_owner(self):
        with self.settings(OWNER_EMAIL="saeed@example.com"), self.captureOnCommitCallbacks(execute=True):
            cancel_reservation(self.r, by=Reservation.CancelledBy.OWNER)
        tourist = next(m for m in mail.outbox if m.to == ["anna@example.com"])
        self.assertEqual(tourist.reply_to, ["saeed@example.com"])

    def test_office_cancel_email_is_rebuilt_on_resend_only_once_cancelled(self):
        from smtplib import SMTPException
        from rentals import notifications
        from rentals.models import EmailLog
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("down")),                 self.captureOnCommitCallbacks(execute=True):
            cancel_reservation(self.r, by=TOURIST)
        failed = EmailLog.objects.get(kind="booking_cancelled_office")
        self.assertEqual(notifications.resend(failed).status, EmailLog.Status.SENT)
