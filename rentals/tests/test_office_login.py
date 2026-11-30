"""Epic 1 story 5: an office user logs in and sees only their office (R4, AD-4)."""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from rentals.models import Office

PASSWORD = "calm-blue-ferry-42"


def office_with_user(email="mehmet@example.com", status=Office.Status.APPROVED, name="Bosphorus Rent"):
    user = User.objects.create_user(email, email, PASSWORD)
    return Office.objects.create(
        name=name, address="Istiklal Cd. 1", phone="+90 212 555 0101",
        email=email, permit_number="TR-34-0001", status=status, user=user,
    )


class OfficeLoginTests(TestCase):
    def login(self, username="Mehmet@Example.com", password=PASSWORD):
        return self.client.post(reverse("office:login"), {"username": username, "password": password})

    def test_approved_office_logs_in_with_email_in_any_case_and_lands_home(self):
        office_with_user()
        response = self.login()
        self.assertRedirects(response, reverse("office:home"))
        home = self.client.get(reverse("office:home"))
        self.assertContains(home, "<h1 class=\"office-hello\">Merhaba, Bosphorus Rent</h1>", html=True)
        self.assertContains(home, "Upcoming bookings")
        self.assertContains(home, "No bookings yet.")
        self.assertContains(home, "Your cars")
        self.assertContains(home, "Log out")

    def test_suspended_office_can_log_in(self):
        office_with_user(status=Office.Status.SUSPENDED)
        self.assertRedirects(self.login(), reverse("office:home"))

    def test_applied_or_rejected_office_cannot_log_in(self):
        for i, status in enumerate((Office.Status.APPLIED, Office.Status.REJECTED)):
            office_with_user(f"o{i}@example.com", status)
            response = self.login(f"o{i}@example.com")
            self.assertContains(response, "Your office is not approved yet.")
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_and_the_owner_get_the_same_message(self):
        office_with_user()
        User.objects.create_superuser("owner@example.com", "owner@example.com", PASSWORD)
        for username, password in (("mehmet@example.com", "wrong-password-1"), ("owner@example.com", PASSWORD)):
            response = self.login(username, password)
            self.assertContains(response, "Please enter the email and password of your office account.")
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_is_a_post_and_returns_to_login(self):
        office_with_user()
        self.login()
        self.assertEqual(self.client.get(reverse("office:logout")).status_code, 405)
        response = self.client.post(reverse("office:logout"))
        self.assertRedirects(response, reverse("office:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_page_links_to_apply(self):
        self.assertContains(self.client.get(reverse("office:login")), reverse("office:apply"))


class OfficeRequiredTests(TestCase):
    def test_anonymous_visitor_is_sent_to_login(self):
        response = self.client.get(reverse("office:home"))
        self.assertRedirects(response, f"{reverse('office:login')}?next=/office/")

    def test_owner_gets_403_and_stays_logged_in(self):
        owner = User.objects.create_superuser("owner", "owner@example.com", PASSWORD)
        self.client.force_login(owner)
        self.assertEqual(self.client.get(reverse("office:home")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

    def test_office_rejected_after_login_is_shut_out(self):
        office = office_with_user()
        self.client.force_login(office.user)
        Office.objects.filter(pk=office.pk).update(status=Office.Status.REJECTED)
        self.assertEqual(self.client.get(reverse("office:home")).status_code, 403)

    def test_each_office_sees_only_its_own_home(self):
        office_with_user()
        other = office_with_user("ali@example.com", name="Galata Cars")
        self.client.force_login(other.user)
        home = self.client.get(reverse("office:home"))
        self.assertContains(home, "Galata Cars")
        self.assertNotContains(home, "Bosphorus Rent")
