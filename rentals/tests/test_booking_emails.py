"""Epic 3 story 2: the tourist and the office are emailed about each booking (R12, R13)."""
import re

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from rentals import notifications
from rentals.booking import BookingUnavailable, last_cancel_day
from rentals.models import Car, EmailLog, Office, Reservation
from rentals.samples import create_sample_office

from .helpers import FRI_4, SUN_6, PinnedTodayMixin, book


@override_settings(SITE_URL="https://cars.example.com", OWNER_EMAIL="saeed@example.com")
class BookingEmailTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # today is 1 Dec 2026
        create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")

    def book(self):
        with self.captureOnCommitCallbacks(execute=True):
            return book(self.car, FRI_4, SUN_6, "Anna Becker", "anna@example.com")

    def test_one_booking_sends_two_emails_after_commit(self):
        r = self.book()
        self.assertEqual(len(mail.outbox), 2)
        tourist, office = mail.outbox
        self.assertEqual((tourist.to, tourist.subject), (["anna@example.com"], "Your booking: Toyota Corolla, Fri 4 Dec"))
        self.assertEqual(tourist.reply_to, ["bosphorus@example.com"])
        for text in ("Toyota Corolla", "Friday 4 December 2026", "Sunday 6 December 2026", "2,900 TRY",
                     "Bosphorus Rent", "Istiklal Cd. 1, Beyoglu, Istanbul", "+90 212 555 0101",
                     "until the end of Thursday 3 December"):
            self.assertIn(text, tourist.body)
        self.assertIn(f"https://cars.example.com/booking/{r.cancel_token}/", tourist.body)
        self.assertEqual((office.to, office.subject),
                         (["bosphorus@example.com"], "New booking: Toyota Corolla, Fri 4 Dec to Sun 6 Dec"))
        self.assertEqual(office.reply_to, ["anna@example.com"])
        for text in ("Toyota Corolla", "2,900 TRY", "Anna Becker, anna@example.com"):
            self.assertIn(text, office.body)

    def test_the_private_link_is_never_stored(self):
        r = self.book()
        logs = EmailLog.objects.filter(reservation=r)
        self.assertEqual(logs.count(), 2)
        for log in logs:
            self.assertNotIn(r.cancel_token, log.body)

    def test_a_refused_booking_sends_nothing(self):
        self.book()
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True), self.assertRaises(BookingUnavailable):
            book(self.car, FRI_4, SUN_6, "Ben", "ben@example.com")
        self.assertEqual(mail.outbox, [])

    def test_resending_a_failed_confirmation_rebuilds_the_link(self):
        from smtplib import SMTPException
        from unittest import mock
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("down")):
            r = self.book()
        failed = EmailLog.objects.get(kind="booking_confirmed")
        notifications.resend(failed)
        self.assertIn(f"/booking/{r.cancel_token}/", mail.outbox[-1].body)
        failed.refresh_from_db()
        self.assertEqual(failed.status, EmailLog.Status.REPLACED)

    def test_last_cancel_day_is_the_day_before_pickup(self):
        r = self.book()
        self.assertEqual(str(last_cancel_day(r)), "2026-12-03")


class PrivateBookingPageTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()
        create_sample_office()
        self.r = book(Car.objects.get(name="Toyota Corolla"), FRI_4, SUN_6)

    def test_the_link_shows_the_booking(self):
        page = self.client.get(reverse("booking", args=[self.r.cancel_token]))
        self.assertContains(page, "Your booking")
        self.assertContains(page, "Bosphorus Rent")

    def test_a_wrong_token_is_404(self):
        self.assertEqual(self.client.get(reverse("booking", args=["nope"])).status_code, 404)


class PriceEdgeTests(PinnedTodayMixin, TestCase):
    """Story 3.1 review: price state on the field-error path; cancelled bookings everywhere."""

    def setUp(self):
        super().setUp()
        create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")
        self.url = reverse("reserve", args=[self.car.pk]) + "?pickup_date=2026-12-04&return_date=2026-12-06"

    def test_get_carries_the_shown_total(self):
        self.assertContains(self.client.get(self.url), 'name="shown_total_try" value="2900"')

    def test_field_error_after_a_price_change_says_so(self):
        Car.objects.filter(pk=self.car.pk).update(daily_rate_try=1500)
        response = self.client.post(self.url, {"name": "", "email": "a@example.com", "shown_total_try": "2900"})
        self.assertContains(response, "The price changed; please check it again.")
        self.assertContains(response, 'value="3000"')

    def test_cancelled_bookings_do_not_count_anywhere(self):
        from rentals.booking import has_future_bookings, with_availability
        r = book(self.car, FRI_4, SUN_6)
        Reservation.objects.filter(pk=r.pk).update(status=Reservation.Status.CANCELLED)
        car = with_availability(Car.objects.filter(pk=self.car.pk), FRI_4, SUN_6).get()
        self.assertFalse(car.booked)
        self.assertFalse(has_future_bookings(self.car))
        self.assertEqual(Office.objects.count(), 1)


@override_settings(SITE_URL="https://cars.example.com")
class EpicThreeSweepTests(PinnedTodayMixin, TestCase):
    """Story 3.4: fixes found by the epic review."""

    def setUp(self):
        super().setUp()
        self.office = create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")

    def failed_booking(self):
        from smtplib import SMTPException
        from unittest import mock
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("down")):
            with self.captureOnCommitCallbacks(execute=True):
                return book(self.car, FRI_4, SUN_6, "Anna", "anna@example.com")

    def test_resend_goes_to_the_offices_current_address(self):
        self.failed_booking()
        Office.objects.filter(pk=self.office.pk).update(email="new-desk@example.com")
        failed = EmailLog.objects.get(kind="booking_received")
        new = notifications.resend(failed)
        self.assertEqual((new.to, new.status), ("new-desk@example.com", EmailLog.Status.SENT))
        self.assertEqual(mail.outbox[-1].to, ["new-desk@example.com"])
        self.assertEqual(mail.outbox[-1].reply_to, ["anna@example.com"])

    def test_a_cancelled_booking_is_never_reconfirmed(self):
        r = self.failed_booking()
        Reservation.objects.filter(pk=r.pk).update(status=Reservation.Status.CANCELLED)
        self.assertIsNone(notifications.resend(EmailLog.objects.get(kind="booking_confirmed")))
        self.assertEqual(mail.outbox, [])

    def test_private_page_is_not_cached_or_indexed(self):
        r = book(self.car, FRI_4, SUN_6)
        page = self.client.get(reverse("booking", args=[r.cancel_token]))
        self.assertEqual(page["X-Robots-Tag"], "noindex, nofollow")
        self.assertIn("no-store", page["Cache-Control"])

    def test_cancelled_booking_page_says_so(self):
        r = book(self.car, FRI_4, SUN_6)
        Reservation.objects.filter(pk=r.pk).update(status=Reservation.Status.CANCELLED)
        self.assertContains(self.client.get(reverse("booking", args=[r.cancel_token])), "This booking is cancelled.")


class TwoOfficesJourneyTests(PinnedTodayMixin, TestCase):
    """Epic 3 end to end: search across two offices, book, both sides told, confirmation."""

    def test_search_book_email_confirm(self):
        create_sample_office()
        create_sample_office(name="Galata Cars", email="galata@example.com", permit_number="TR-34-0002",
                             cars=[("Seat Leon", "Manual", 5, 1600, 5000, "Full-to-full", "Unlimited", "Basic")])
        dates = "?pickup_date=2026-12-04&return_date=2026-12-06"
        page = self.client.get(reverse("car_list") + dates)
        self.assertContains(page, "Permit TR-34-0001")
        self.assertContains(page, "Galata Cars · Beyoğlu (Taksim, Galata) · <span class=\"nowrap\">Permit TR-34-0002</span>")
        leon = Car.objects.get(name="Seat Leon")
        with self.captureOnCommitCallbacks(execute=True):
            done = self.client.post(reverse("reserve", args=[leon.pk]) + dates,
                                    {"name": "Anna", "email": "anna@example.com", "shown_total_try": "3200"},
                                    follow=True)
        self.assertContains(done, "Galata Cars")
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["anna@example.com", "galata@example.com"])
        self.assertContains(self.client.get(reverse("car_list") + dates), "Not available for these dates")
