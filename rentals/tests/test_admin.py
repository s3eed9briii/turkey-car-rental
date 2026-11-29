"""Story 9: the owner sees all reservations in the admin."""
from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from rentals.booking import create_reservation
from rentals.models import Car, Reservation

from .helpers import book, SampleCarsMixin, FRI_4, MON_7, SAT_5, SUN_6, PinnedTodayMixin


class OwnerAdminTests(SampleCarsMixin, PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # PinnedTodayMixin: today is 1 Dec 2026
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.corolla = Car.objects.get(name="Toyota Corolla")
        self.reservation = book(self.corolla, FRI_4, SUN_6, "Anna Becker", "anna@example.com")
        self.list_url = reverse("admin:rentals_reservation_changelist")


    def test_logged_out_visitor_sees_only_the_login_page(self):
        for url in (reverse("admin:index"), self.list_url):
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('admin:login')}?next={url}")
        login_page = self.client.get(reverse("admin:login"))
        self.assertNotContains(login_page, "anna@example.com")

    def test_owner_sees_every_field_of_every_reservation_newest_first(self):
        book(Car.objects.get(name="Renault Clio"), SAT_5, MON_7, "Ben Ade", "ben@example.com")
        self.client.force_login(self.owner)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        changelist = response.context["cl"]
        names = [getattr(f, "__name__", f) for f in changelist.list_display]  # status is a coloured pill
        self.assertEqual(
            names,
            ["action_checkbox", "created_at", "office_name", "car_name", "pickup_date", "return_date",
             "name", "email", "total_try", "total_usd", "status_pill"],
        )
        # Newest first: Ben booked after Anna.
        self.assertEqual([r.name for r in changelist.result_list], ["Ben Ade", "Anna Becker"])
        # Each row's cells, read from the rendered table.
        for car, pickup, return_date, name, email, total_try, total_usd in (
            ("Toyota Corolla", "Dec. 4, 2026", "Dec. 6, 2026", "Anna Becker", "anna@example.com", "2900", "67"),
            ("Renault Clio", "Dec. 5, 2026", "Dec. 7, 2026", "Ben Ade", "ben@example.com", "2500", "58"),
        ):
            self.assertContains(response, f'<td class="field-pickup_date nowrap">{pickup}</td>', html=True)
            self.assertContains(response, f'<td class="field-return_date nowrap">{return_date}</td>', html=True)
            self.assertContains(response, f'<td class="field-name">{name}</td>', html=True)
            self.assertContains(response, f'<td class="field-email">{email}</td>', html=True)
            self.assertContains(response, f'<td class="field-total_try">{total_try}</td>', html=True)
            self.assertContains(response, f'<td class="field-total_usd">{total_usd}</td>', html=True)
            self.assertContains(response, car)
        self.assertContains(response, 'class="field-created_at nowrap"', count=2)

    def test_owner_cannot_add_or_edit_reservations(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("admin:rentals_reservation_add")).status_code, 403)
        change_url = reverse("admin:rentals_reservation_change", args=[self.reservation.id])
        # The detail page opens read-only (view permission), but a change is refused.
        self.assertEqual(self.client.get(change_url).status_code, 200)
        response = self.client.post(change_url, {"name": "Changed"})
        self.assertEqual(response.status_code, 403)
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.name, "Anna Becker")

    def test_owner_cancels_instead_of_deleting(self):
        def corolla_available():
            response = self.client.get(reverse("car_list"), {"pickup_date": "2026-12-04", "return_date": "2026-12-06"})
            return next(car.available for car in response.context["cars"] if car.name == "Toyota Corolla")

        self.assertFalse(corolla_available())  # booked
        self.client.force_login(self.owner)
        delete_url = reverse("admin:rentals_reservation_delete", args=[self.reservation.id])
        self.assertEqual(self.client.post(delete_url, {"post": "yes"}).status_code, 403)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.list_url, {"action": "cancel_bookings",
                                                        "_selected_action": [self.reservation.id]}, follow=True)
        self.assertContains(response, "Cancelled 1.")
        self.reservation.refresh_from_db()
        self.assertEqual((self.reservation.status, self.reservation.cancelled_by),
                         (Reservation.Status.CANCELLED, Reservation.CancelledBy.OWNER))
        self.assertTrue(corolla_available())  # free again
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["anna@example.com", "bosphorus@example.com"])
        # Cancelling again changes nothing and sends nothing.
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.list_url, {"action": "cancel_bookings",
                                                        "_selected_action": [self.reservation.id]}, follow=True)
        self.assertContains(response, "Skipped 1 already cancelled.")
        self.assertEqual(len(mail.outbox), 2)

    def test_owner_finds_bookings_by_email_and_sees_the_office(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.list_url, {"q": "anna@example.com"})
        self.assertEqual([r.name for r in response.context["cl"].result_list], ["Anna Becker"])
        self.assertContains(response, '<td class="field-office_name">Bosphorus Rent</td>', html=True)

    def test_the_private_link_is_not_shown_in_the_admin(self):
        self.client.force_login(self.owner)
        page = self.client.get(reverse("admin:rentals_reservation_change", args=[self.reservation.id]))
        self.assertNotContains(page, self.reservation.cancel_token)


class OwnerDashboardTests(SampleCarsMixin, PinnedTodayMixin, TestCase):
    """The admin start page in Rota's look, with what needs the owner first."""

    def setUp(self):
        super().setUp()
        self.client.force_login(User.objects.create_superuser("owner", "owner@example.com", "test-only-password"))

    def test_rota_look_and_dashboard(self):
        from rentals.models import EmailLog, Office
        Office.objects.create(name="New", address="A", phone="1", email="new@example.com", permit_number="P")
        EmailLog.objects.create(to="x@example.com", subject="S", body="B", status=EmailLog.Status.FAILED)
        page = self.client.get(reverse("admin:index"))
        self.assertContains(page, "/static/rentals/admin.css")
        self.assertContains(page, "Needs you")
        self.assertContains(page, "offices waiting for your approval")
        self.assertContains(page, "?status__exact=applied")
        self.assertContains(page, "emails that failed to send")
        self.assertContains(page, "cars tourists can book")
        self.assertNotContains(page, "Groups")  # one owner: no groups to manage
        self.assertContains(page, "Bookings")  # friendlier than "Reservations"
