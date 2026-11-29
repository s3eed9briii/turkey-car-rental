"""Epic 1 story 7: the owner emails an office a new set-password link (R4)."""
import re

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from rentals.models import EmailLog, Office

from .test_office_login import PASSWORD, office_with_user


class PasswordLinkTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.client.force_login(self.owner)
        self.office = office_with_user()

    def send(self, office):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("admin:rentals_office_changelist"),
                                    {"action": "send_password_links", "_selected_action": [office.pk]},
                                    follow=True)

    def test_link_sets_a_new_password_and_the_old_one_stops_working(self):
        response = self.send(self.office)
        self.assertContains(response, "Emailed a link to 1.")
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual((email.to, email.subject), (["mehmet@example.com"], "Choose a new password"))
        self.assertNotIn("/set-password/", EmailLog.objects.get().body)  # never stored
        link = re.search(r"https?://\S+(/office/set-password/\S+/)", email.body).group(1)
        self.client.logout()
        page = self.client.get(link, follow=True)
        self.client.post(page.redirect_chain[-1][0],
                         {"new_password1": "new-green-ferry-77", "new_password2": "new-green-ferry-77"})
        user = User.objects.get(pk=self.office.user.pk)
        self.assertTrue(user.check_password("new-green-ferry-77"))
        self.assertFalse(user.check_password(PASSWORD))

    def test_offices_not_approved_get_nothing(self):
        for i, status in enumerate((Office.Status.SUSPENDED, Office.Status.REJECTED, Office.Status.APPLIED)):
            office = office_with_user(f"o{i}@example.com", status)
            response = self.send(office)
            self.assertContains(response, "Skipped 1")
        self.assertEqual(mail.outbox, [])
