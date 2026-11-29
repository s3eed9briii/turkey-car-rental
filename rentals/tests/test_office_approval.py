"""Epic 1 story 4: the owner approves or rejects an office; it sets a password (R2)."""
import re

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from rentals import offices
from rentals.models import EmailLog, Office


def make_office(email="mehmet@example.com", status=Office.Status.APPLIED):
    return Office.objects.create(
        name="Bosphorus Rent", address="Istiklal Cd. 1", phone="+90 212 555 0101",
        email=email, permit_number="TR-34-0001", status=status,
    )


@override_settings(SITE_URL="https://cars.example.com")
class ApproveRejectTests(TestCase):
    def setUp(self):
        self.office = make_office()

    def approve(self):
        with self.captureOnCommitCallbacks(execute=True):
            return offices.approve(self.office)

    def reject(self):
        with self.captureOnCommitCallbacks(execute=True):
            return offices.reject(self.office)

    def test_approving_creates_one_plain_user_and_emails_a_link(self):
        self.assertTrue(self.approve())
        self.office.refresh_from_db()
        self.assertEqual(self.office.status, Office.Status.APPROVED)
        user = User.objects.get()
        self.assertEqual(self.office.user, user)
        self.assertEqual((user.username, user.email), ("mehmet@example.com", "mehmet@example.com"))
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["mehmet@example.com"])
        self.assertEqual(mail.outbox[0].subject, "Your office is approved")
        self.assertRegex(mail.outbox[0].body, r"https://cars\.example\.com/office/set-password/\S+/\S+/")

    def test_approving_twice_does_nothing_new(self):
        self.approve()
        self.assertFalse(self.approve())
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_rejecting_emails_the_office_and_makes_no_user(self):
        self.assertTrue(self.reject())
        self.office.refresh_from_db()
        self.assertEqual(self.office.status, Office.Status.REJECTED)
        self.assertFalse(User.objects.exists())
        self.assertEqual(mail.outbox[0].subject, "Your application to Istanbul Car Rental")

    def test_a_rejected_office_cannot_be_approved_and_vice_versa(self):
        self.reject()
        self.assertFalse(self.approve())
        other = make_office("ali@example.com")
        with self.captureOnCommitCallbacks(execute=True):
            offices.approve(other)
            self.assertFalse(offices.reject(other))
        self.assertEqual(len(mail.outbox), 2)

    def test_approval_never_takes_over_an_existing_account(self):
        User.objects.create_superuser("Mehmet@example.com", "x@example.com", "test-only-password")
        with self.assertRaises(offices.OfficeError):
            self.approve()
        self.office.refresh_from_db()
        self.assertEqual(self.office.status, Office.Status.APPLIED)
        self.assertIsNone(self.office.user)
        self.assertEqual(mail.outbox, [])


class SetPasswordTests(TestCase):
    def setUp(self):
        self.office = make_office()
        with self.captureOnCommitCallbacks(execute=True):
            offices.approve(self.office)
        self.link = re.search(r"https?://\S+(/office/set-password/\S+/)", mail.outbox[0].body).group(1)

    def test_link_lets_the_office_choose_a_password_once(self):
        page = self.client.get(self.link, follow=True)
        self.assertContains(page, "<h1>Choose your password</h1>", html=True)
        form_url = page.redirect_chain[-1][0]  # Django moves the token out of the address
        response = self.client.post(form_url, {"new_password1": "calm-blue-ferry-42",
                                               "new_password2": "calm-blue-ferry-42"})
        self.assertRedirects(response, reverse("office:set_password_done"))
        user = User.objects.get()
        self.assertTrue(user.check_password("calm-blue-ferry-42"))
        # Used once: the same link no longer works.
        again = self.client.get(self.link, follow=True)
        self.assertContains(again, "This link no longer works.")

    def test_bad_link_says_it_no_longer_works(self):
        response = self.client.get("/office/set-password/MQ/bad-token/")
        self.assertContains(response, "This link no longer works.")

    def test_mismatched_passwords_show_an_error_and_are_not_echoed(self):
        page = self.client.get(self.link, follow=True)
        response = self.client.post(page.redirect_chain[-1][0], {
            "new_password1": "calm-blue-ferry-42", "new_password2": "other-blue-ferry-42"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="field-error"')
        self.assertNotContains(response, "calm-blue-ferry-42")
        self.assertFalse(User.objects.get().has_usable_password())

    def test_there_is_no_public_forgot_password_page(self):
        for url in ("/office/password-reset/", "/office/forgot-password/", "/office/set-password/"):
            self.assertEqual(self.client.get(url).status_code, 404)


class OfficeAdminActionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(self.owner)
        self.office = make_office()
        self.list_url = reverse("admin:rentals_office_changelist")

    def run_action(self, action):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(self.list_url, {"action": action, "_selected_action": [self.office.pk]},
                                    follow=True)

    def test_approve_action(self):
        response = self.run_action("approve_offices")
        self.assertContains(response, "Approved 1.")
        self.office.refresh_from_db()
        self.assertEqual(self.office.status, Office.Status.APPROVED)
        self.assertEqual(EmailLog.objects.filter(office=self.office).count(), 1)

    def test_approve_again_is_skipped(self):
        self.run_action("approve_offices")
        response = self.run_action("approve_offices")
        self.assertContains(response, "Skipped 1")
        self.assertEqual(User.objects.count(), 2)  # the owner and the one office user

    def test_reject_action(self):
        response = self.run_action("reject_offices")
        self.assertContains(response, "Rejected 1.")
        self.office.refresh_from_db()
        self.assertEqual(self.office.status, Office.Status.REJECTED)

    def test_approval_refused_for_an_existing_account_is_reported(self):
        User.objects.create_user("mehmet@example.com")
        response = self.run_action("approve_offices")
        self.assertContains(response, "already exists")

    def test_email_is_read_only_once_the_office_has_a_user(self):
        self.run_action("approve_offices")
        response = self.client.get(reverse("admin:rentals_office_change", args=[self.office.pk]))
        self.assertNotContains(response, 'name="email"')


class ApprovalReviewTests(TestCase):
    """Story 4 review: links stay private and only the owner approves."""

    def setUp(self):
        self.office = make_office()

    def approve(self):
        with self.captureOnCommitCallbacks(execute=True):
            offices.approve(self.office)
        self.office.refresh_from_db()

    def test_stored_email_has_no_working_link(self):
        self.approve()
        log = EmailLog.objects.get()
        self.assertIn("/office/set-password/", mail.outbox[0].body)
        self.assertNotIn("/office/set-password/", log.body)
        self.assertIn("[one-time link removed]", log.body)

    def test_resending_a_failed_approval_sends_a_fresh_link(self):
        from smtplib import SMTPException
        from unittest import mock
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("down")):
            self.approve()
        failed = EmailLog.objects.get()
        from rentals import notifications
        notifications.resend(failed)
        self.assertEqual(len(mail.outbox), 1)
        self.assertRegex(mail.outbox[0].body, r"/office/set-password/\S+/\S+/")
        failed.refresh_from_db()
        self.assertEqual(failed.status, EmailLog.Status.REPLACED)
        new = EmailLog.objects.exclude(pk=failed.pk).get()
        self.assertEqual(new.status, EmailLog.Status.SENT)
        self.assertIn(f"#{new.pk}", failed.error)
        for log in (failed, new):
            self.assertNotIn("/set-password/", log.body)

    def test_resend_for_an_office_no_longer_approved_sends_nothing(self):
        from smtplib import SMTPException
        from unittest import mock
        from rentals import notifications
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("down")):
            self.approve()
        Office.objects.filter(pk=self.office.pk).update(status=Office.Status.SUSPENDED)
        failed = EmailLog.objects.get()
        notifications.resend(failed)
        self.assertEqual(mail.outbox, [])
        failed.refresh_from_db()
        self.assertEqual(failed.status, EmailLog.Status.FAILED)

    def test_set_password_link_refuses_the_owner_and_suspended_offices(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")

        def link_for(user):
            return reverse("office:set_password", kwargs={
                "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": default_token_generator.make_token(user)})

        self.assertContains(self.client.get(link_for(owner), follow=True), "This link no longer works.")
        self.approve()
        Office.objects.filter(pk=self.office.pk).update(status=Office.Status.SUSPENDED)
        self.assertContains(self.client.get(link_for(self.office.user), follow=True),
                            "This link no longer works.")

    def test_staff_who_are_not_the_owner_cannot_approve(self):
        from django.contrib.auth.models import Permission
        staff = User.objects.create_user("helper", "h@example.com", "test-only-password", is_staff=True)
        staff.user_permissions.add(*Permission.objects.filter(codename__in=["view_office", "change_office"]))
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:rentals_office_changelist"))
        self.assertNotContains(response, "approve_offices")
        self.assertEqual(self.client.get(reverse("admin:rentals_emaillog_changelist")).status_code, 403)
