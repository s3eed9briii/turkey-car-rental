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
