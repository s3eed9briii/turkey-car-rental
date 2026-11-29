"""Epic 1 end to end: an office applies, is approved, sets a password, logs in,
is suspended and reinstated (EXPERIENCE.md key flow "Saeed approves an office")."""
import re

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from rentals.models import Office

from .test_office_apply import APPLY_URL, VALID

NEW_PASSWORD = "calm-blue-ferry-42"
PAUSED = "Your office is paused."


@override_settings(OWNER_EMAIL="saeed@example.com", SITE_URL="https://cars.example.com")
class OfficeJourneyTests(TestCase):
    def admin_action(self, action, office):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("admin:rentals_office_changelist"),
                                    {"action": action, "_selected_action": [office.pk]}, follow=True)

    def test_apply_approve_set_password_log_in_suspend_reinstate(self):
        # 1. Mehmet applies; Saeed is emailed.
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(APPLY_URL, VALID)
        office = Office.objects.get()
        self.assertEqual(mail.outbox[-1].to, ["saeed@example.com"])

        # 2. Saeed approves it in the admin; Mehmet gets a link.
        owner = User.objects.create_superuser("owner", "saeed@example.com", "test-only-password")
        self.client.force_login(owner)
        self.assertContains(self.admin_action("approve_offices", office), "Approved 1.")
        link = re.search(r"https://cars\.example\.com(/office/set-password/\S+/)", mail.outbox[-1].body).group(1)

        # 3. Mehmet sets his password (the owner's session is not his).
        self.client.logout()
        page = self.client.get(link, follow=True)
        self.client.post(page.redirect_chain[-1][0], {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD})

        # 4. He logs in and lands on his own empty home page.
        response = self.client.post(reverse("office:login"),
                                    {"username": "Mehmet@Example.com", "password": NEW_PASSWORD}, follow=True)
        self.assertContains(response, "<h1>Bosphorus Rent</h1>", html=True)
        self.assertContains(response, "No bookings yet.")
        mehmet = self.client.session["_auth_user_id"]

        # 5. Saeed suspends him: he still logs in and sees the banner.
        self.client.force_login(owner)
        self.admin_action("suspend_offices", office)
        self.client.force_login(User.objects.get(pk=mehmet))
        self.assertContains(self.client.get(reverse("office:home")), PAUSED)

        # 6. Reinstated: same user, no banner.
        self.client.force_login(owner)
        self.admin_action("reinstate_offices", office)
        self.client.force_login(User.objects.get(pk=mehmet))
        self.assertNotContains(self.client.get(reverse("office:home")), PAUSED)
        self.assertEqual(User.objects.filter(is_superuser=False).count(), 1)
        self.assertEqual(
            [m.subject for m in mail.outbox],
            ["New office application: Bosphorus Rent", "Your office is approved",
             "Your office is paused", "Your office is active again"],
        )


class SweepTests(TestCase):
    """Story 8: fixes found by the epic review."""

    def test_owner_replies_to_the_office_and_offices_reply_to_the_owner(self):
        with self.settings(OWNER_EMAIL="saeed@example.com"):
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(APPLY_URL, VALID)
            from rentals import offices
            with self.captureOnCommitCallbacks(execute=True):
                offices.reject(Office.objects.get())
        self.assertEqual(mail.outbox[0].reply_to, ["mehmet@example.com"])
        self.assertEqual(mail.outbox[1].reply_to, ["saeed@example.com"])

    def test_offices_cannot_be_deleted_in_the_admin(self):
        office = Office.objects.create(name="A", address="B", phone="1", email="a@example.com",
                                       permit_number="P")
        owner = User.objects.create_superuser("owner", "o@example.com", "test-only-password")
        self.client.force_login(owner)
        url = reverse("admin:rentals_office_delete", args=[office.pk])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_refuses_an_email_too_long_for_a_login(self):
        from django.core.exceptions import ValidationError
        office = Office(name="A", address="B", phone="1", email="a" * 150 + "@example.com", permit_number="P")
        with self.assertRaises(ValidationError):
            office.full_clean()
