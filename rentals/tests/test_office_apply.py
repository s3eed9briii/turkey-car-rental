"""Epic 1 story 2: an office applies (R1) and the owner sees it in the admin (R5)."""
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from rentals.forms import OfficeApplyForm
from rentals.models import Office

from .helpers import error_under

APPLY_URL = "/office/apply/"

VALID = {
    "name": "Bosphorus Rent",
    "address": "Istiklal Cd. 1, Beyoglu, Istanbul",
    "district": "beyoglu",
    "phone": "+90 212 555 0101",
    "email": "Mehmet@Example.com",
    "permit_number": "TR-34-0001",
}


class ApplyPageTests(TestCase):
    def test_apply_page_shows_the_form_with_its_copy(self):
        self.assertEqual(reverse("office:apply"), APPLY_URL)
        response = self.client.get(APPLY_URL)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "rentals/base.html")
        self.assertContains(response, "<h1>List your cars</h1>", html=True)
        self.assertContains(response, "We check every office before it goes live.")
        for label in ("Business name", "Address", "Phone", "Email", "Rental permit number"):
            self.assertContains(response, label)

    def test_valid_application_stores_an_applied_office_with_lower_cased_email(self):
        response = self.client.post(APPLY_URL, VALID)
        self.assertRedirects(response, reverse("office:apply_done"))
        office = Office.objects.get()
        self.assertEqual(office.status, Office.Status.APPLIED)
        self.assertEqual(office.email, "mehmet@example.com")
        self.assertEqual(office.name, "Bosphorus Rent")
        self.assertEqual(office.permit_number, "TR-34-0001")

    def test_thanks_page_says_we_will_email(self):
        response = self.client.post(APPLY_URL, VALID, follow=True)
        self.assertContains(response, "Thanks. We'll email you when your office is approved.")

    def test_duplicate_email_in_any_case_is_refused(self):
        self.client.post(APPLY_URL, VALID)
        response = self.client.post(APPLY_URL, {**VALID, "name": "Other", "email": "mehmet@EXAMPLE.com"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, error_under("email", "An office with this email has already applied"), html=True)
        self.assertEqual(Office.objects.count(), 1)

    def test_duplicate_saved_at_the_same_moment_is_refused_not_a_500(self):
        # Another request saved the same email between our check and our save:
        # skip the form's checks so the database's unique rule is what refuses it.
        self.client.post(APPLY_URL, VALID)
        skip_check = lambda form: form.cleaned_data["email"].lower()  # noqa: E731
        with (
            mock.patch.object(OfficeApplyForm, "clean_email", skip_check),
            mock.patch.object(OfficeApplyForm, "validate_unique", lambda form: None),
        ):
            response = self.client.post(APPLY_URL, VALID)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Office.objects.count(), 1)
        self.assertContains(response, error_under("email", "An office with this email has already applied"), html=True)

    def test_empty_form_shows_every_error_and_focuses_the_first(self):
        response = self.client.post(APPLY_URL, {})
        self.assertEqual(response.status_code, 200)
        for field, message in (
            ("name", "Please enter your business name"),
            ("address", "Please enter your address"),
            ("phone", "Please enter a phone number"),
            ("email", "Please enter a valid email"),
            ("permit_number", "Please enter your rental permit number"),
        ):
            self.assertContains(response, error_under(field, message), html=True)
        self.assertEqual(response.context["form"].first_error_field, "name")
        self.assertFalse(Office.objects.exists())

    def test_bad_email_is_refused(self):
        response = self.client.post(APPLY_URL, {**VALID, "email": "not-an-email"})
        self.assertContains(response, error_under("email", "Please enter a valid email"), html=True)
        self.assertFalse(Office.objects.exists())


class OfficeAdminTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.office = Office.objects.create(
            name="Bosphorus Rent", address="Istiklal Cd. 1", phone="+90 212 555 0101",
            email="mehmet@example.com", permit_number="TR-34-0001",
        )
        self.client.force_login(self.owner)

    def test_owner_sees_each_office_with_status_and_permit_number(self):
        response = self.client.get(reverse("admin:rentals_office_changelist"))
        self.assertEqual(response.status_code, 200)
        names = [getattr(f, "__name__", f) for f in response.context["cl"].list_display]
        self.assertEqual(
            names, ["action_checkbox", "name", "status_pill", "district", "permit_number", "email", "phone", "created_at"],
        )
        self.assertContains(response, '<span class="rota-pill rota-pill-lime">Applied</span>', html=True)
        self.assertContains(response, '<td class="field-permit_number">TR-34-0001</td>', html=True)

    def test_status_cannot_be_changed_in_the_admin(self):
        url = reverse("admin:rentals_office_change", args=[self.office.pk])
        data = {"name": "Bosphorus Rent", "address": "Istiklal Cd. 1", "phone": "+90 212 555 0101",
                "email": "mehmet@example.com", "permit_number": "TR-34-0001", "status": "approved"}
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("admin:rentals_office_changelist"))  # the save worked
        self.office.refresh_from_db()
        self.assertEqual(self.office.status, Office.Status.APPLIED)

    def test_email_saved_in_the_admin_is_lower_cased(self):
        url = reverse("admin:rentals_office_change", args=[self.office.pk])
        data = {"name": "Bosphorus Rent", "address": "Istiklal Cd. 1", "phone": "+90 212 555 0101",
                "email": "Mehmet@Example.COM", "permit_number": "TR-34-0001"}
        self.client.post(url, data)
        self.office.refresh_from_db()
        self.assertEqual(self.office.email, "mehmet@example.com")

    def test_offices_cannot_be_added_in_the_admin(self):
        response = self.client.get(reverse("admin:rentals_office_add"))
        self.assertEqual(response.status_code, 403)
