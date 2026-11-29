"""Epic 1 story 6: the owner suspends and reinstates an office (R3)."""
from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse

from rentals import offices
from rentals.models import Office
from rentals.views.office import office_required

from .test_office_login import office_with_user

PAUSED = "Your office is paused. You can see your bookings; contact us to reactivate."


@office_required(changes=True)
def a_change_page(request):
    return HttpResponse("changed")


class SuspendReinstateTests(TestCase):
    def setUp(self):
        self.office = office_with_user()
        self.user = self.office.user

    def apply_change(self, change):
        with self.captureOnCommitCallbacks(execute=True):
            result = change(self.office)
        self.office.refresh_from_db()
        return result

    def test_suspended_office_logs_in_and_sees_the_paused_banner(self):
        self.assertTrue(self.apply_change(offices.suspend))
        self.assertEqual(self.office.status, Office.Status.SUSPENDED)
        self.assertEqual(mail.outbox[0].subject, "Your office is paused")
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("office:home")), PAUSED)

    def test_suspended_office_cannot_use_change_pages(self):
        request = RequestFactory().get("/office/cars/new/")
        request.user = self.user
        self.assertEqual(a_change_page(request).content, b"changed")  # approved: allowed
        self.apply_change(offices.suspend)
        request.user = User.objects.get(pk=self.user.pk)
        with self.assertRaises(PermissionDenied):
            a_change_page(request)

    def test_reinstating_reuses_the_same_user_and_clears_the_banner(self):
        self.apply_change(offices.suspend)
        self.assertTrue(self.apply_change(offices.reinstate))
        self.assertEqual(self.office.status, Office.Status.APPROVED)
        self.assertEqual(self.office.user, self.user)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(mail.outbox[-1].subject, "Your office is active again")
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(reverse("office:home")), PAUSED)

    def test_repeating_or_wrong_order_changes_nothing(self):
        self.assertFalse(self.apply_change(offices.reinstate))  # not suspended
        self.apply_change(offices.suspend)
        self.assertFalse(self.apply_change(offices.suspend))
        self.assertEqual(len(mail.outbox), 1)
        applied = Office.objects.create(name="A", address="B", phone="1", email="a@example.com",
                                        permit_number="P")
        self.assertFalse(offices.suspend(applied))


class SuspendAdminTests(TestCase):
    def test_owner_suspends_and_reinstates_from_the_admin(self):
        office = office_with_user()
        owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(owner)
        url = reverse("admin:rentals_office_changelist")
        for action, word, status in (("suspend_offices", "Suspended 1.", Office.Status.SUSPENDED),
                                     ("reinstate_offices", "Reinstated 1.", Office.Status.APPROVED)):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(url, {"action": action, "_selected_action": [office.pk]}, follow=True)
            self.assertContains(response, word)
            office.refresh_from_db()
            self.assertEqual(office.status, status)


class SuspendReviewTests(TestCase):
    """Story 6 review: replies reach the owner, bodies say where to log in, staff can't suspend."""

    def test_suspend_email_has_login_link_and_replies_go_to_the_owner(self):
        office = office_with_user()
        with self.settings(OWNER_EMAIL="saeed@example.com", SITE_URL="https://cars.example.com"):
            with self.captureOnCommitCallbacks(execute=True):
                offices.suspend(office)
        email = mail.outbox[0]
        self.assertIn("https://cars.example.com/office/login/", email.body)
        self.assertEqual(email.reply_to, ["saeed@example.com"])

    def test_staff_who_are_not_the_owner_see_no_office_actions(self):
        from django.contrib.auth.models import Permission
        office_with_user()
        staff = User.objects.create_user("helper", "h@example.com", "test-only-password", is_staff=True)
        staff.user_permissions.add(*Permission.objects.filter(codename__in=["view_office", "change_office"]))
        self.client.force_login(staff)
        page = self.client.get(reverse("admin:rentals_office_changelist"))
        for action in ("suspend_offices", "reinstate_offices", "send_password_links"):
            self.assertNotContains(page, action)

    def test_admin_says_when_a_failed_link_email_is_not_resent(self):
        from smtplib import SMTPException
        from unittest import mock
        from rentals.models import EmailLog
        office = office_with_user()
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("down")):
            with self.captureOnCommitCallbacks(execute=True):
                offices.send_password_link(office)
        offices.suspend(office)
        owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(owner)
        log = EmailLog.objects.get(kind="office_password_link")
        response = self.client.post(reverse("admin:rentals_emaillog_changelist"),
                                    {"action": "resend_emails", "_selected_action": [log.pk]}, follow=True)
        self.assertContains(response, "Not resent 1 (office no longer approved, or an error; see the log).")
