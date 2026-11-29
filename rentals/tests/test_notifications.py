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
