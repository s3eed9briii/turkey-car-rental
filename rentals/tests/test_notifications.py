"""Epic 1 story 3: emails go through notifications.py and are recorded (AD-10)."""
from smtplib import SMTPException
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from rentals.models import EmailLog, Office

from .test_office_apply import APPLY_URL, VALID


@override_settings(OWNER_EMAIL="saeed@example.com", SITE_URL="https://cars.example.com")
class OfficeAppliedEmailTests(TestCase):
    def apply(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(APPLY_URL, VALID)
        return response, callbacks

    def test_applying_emails_the_owner_once_after_commit(self):
        response, callbacks = self.apply()
        self.assertRedirects(response, reverse("office:apply_done"))
        self.assertEqual(len(callbacks), 1)  # queued for after the commit, not sent inside it
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        office = Office.objects.get()
        self.assertEqual(email.to, ["saeed@example.com"])
        self.assertEqual(email.subject, "New office application: Bosphorus Rent")
        self.assertIn("Rental permit number: TR-34-0001", email.body)
        self.assertIn(f"https://cars.example.com/admin/rentals/office/{office.pk}/change/", email.body)

    def test_sent_email_is_logged(self):
        self.apply()
        log = EmailLog.objects.get()
        self.assertEqual(log.status, EmailLog.Status.SENT)
        self.assertEqual(log.to, "saeed@example.com")
        self.assertEqual(log.office, Office.objects.get())
        self.assertIsNotNone(log.sent_at)
        self.assertEqual(log.error, "")

    def test_nothing_is_sent_for_a_refused_application(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(APPLY_URL, {})
        self.assertEqual(mail.outbox, [])
        self.assertFalse(EmailLog.objects.exists())

    def test_failed_send_is_logged_and_the_office_is_still_saved(self):
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("server down")):
            response, _ = self.apply()
        self.assertRedirects(response, reverse("office:apply_done"))
        self.assertEqual(Office.objects.count(), 1)
        log = EmailLog.objects.get()
        self.assertEqual(log.status, EmailLog.Status.FAILED)
        self.assertEqual(log.error, "SMTPException: server down")
        self.assertIsNone(log.sent_at)


class EmailLogAdminTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(self.owner)
        self.log = EmailLog.objects.create(
            to="saeed@example.com", subject="New office application: X", body="Hello",
            status=EmailLog.Status.FAILED, error="SMTPException: server down",
        )
        self.list_url = reverse("admin:rentals_emaillog_changelist")

    def test_owner_sees_failed_emails_with_their_error(self):
        response = self.client.get(self.list_url + "?status__exact=failed")
        self.assertContains(response, "SMTPException: server down")

    def test_resend_sends_the_same_email_and_marks_it_sent(self):
        response = self.client.post(
            self.list_url, {"action": "resend_emails", "_selected_action": [self.log.pk]}, follow=True
        )
        self.assertContains(response, "Sent 1, failed 0.")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual((mail.outbox[0].subject, mail.outbox[0].body), ("New office application: X", "Hello"))
        self.log.refresh_from_db()
        self.assertEqual(self.log.status, EmailLog.Status.SENT)
        self.assertEqual(self.log.error, "")

    def test_resend_that_fails_again_stays_failed(self):
        with mock.patch("rentals.notifications.send_mail", side_effect=SMTPException("still down")):
            response = self.client.post(
                self.list_url, {"action": "resend_emails", "_selected_action": [self.log.pk]}, follow=True
            )
        self.assertContains(response, "Sent 0, failed 1.")
        self.log.refresh_from_db()
        self.assertEqual(self.log.error, "SMTPException: still down")

    def test_log_cannot_be_edited_or_deleted(self):
        self.assertEqual(self.client.get(reverse("admin:rentals_emaillog_add")).status_code, 403)
        delete_url = reverse("admin:rentals_emaillog_delete", args=[self.log.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 403)


class HardeningTests(TestCase):
    """Story 3 review: nothing about an email can break the page that caused it."""

    def test_newline_in_office_name_still_gives_a_one_line_subject(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(APPLY_URL, {**VALID, "name": "Bosphorus\nRent"})
        self.assertEqual(mail.outbox[0].subject, "New office application: Bosphorus Rent")

    def test_a_bug_while_preparing_an_email_is_logged_not_a_500(self):
        with (
            mock.patch("rentals.notifications.render_to_string", side_effect=ValueError("bad template")),
            self.assertLogs("rentals.notifications", "ERROR"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.client.post(APPLY_URL, VALID)
        self.assertRedirects(response, reverse("office:apply_done"))
        self.assertEqual(Office.objects.count(), 1)

    def test_resend_skips_emails_already_sent(self):
        owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(owner)
        log = EmailLog.objects.create(to="a@example.com", subject="S", body="B", status=EmailLog.Status.SENT)
        response = self.client.post(reverse("admin:rentals_emaillog_changelist"),
                                    {"action": "resend_emails", "_selected_action": [log.pk]}, follow=True)
        self.assertContains(response, "Skipped 1 not failed.")
        self.assertEqual(mail.outbox, [])


class DeployCheckTests(TestCase):
    def test_placeholder_email_settings_fail_the_deploy_check(self):
        from rentals.checks import email_settings_are_real
        with override_settings(DEBUG=False, SITE_URL="http://localhost:8000", OWNER_EMAIL="owner@example.com",
                               DEFAULT_FROM_EMAIL="x <noreply@example.com>", CONTACT_EMAIL="owner@example.com",
                               SITE_OPERATOR="the site owner", MAILERS={"default": {}}):
            ids = sorted(e.id for e in email_settings_are_real(None))
        # SITE_URL, OWNER_EMAIL, DEFAULT_FROM_EMAIL, CONTACT_EMAIL; email login; operator.
        self.assertEqual(ids, ["rentals.E001"] * 4 + ["rentals.E002", "rentals.E003"])

    def test_real_settings_pass(self):
        from rentals.checks import email_settings_are_real
        mailers = {"default": {"OPTIONS": {"username": "u", "password": "p"}}}
        with override_settings(DEBUG=False, SITE_URL="https://cars.test-site.tr", OWNER_EMAIL="saeed@mail.tr",
                               DEFAULT_FROM_EMAIL="Cars <hello@cars.tr>", CONTACT_EMAIL="hello@cars.tr",
                               SITE_OPERATOR="Saeed", MAILERS=mailers):
            self.assertEqual(email_settings_are_real(None), [])
