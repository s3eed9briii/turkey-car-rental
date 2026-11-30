"""Epic 5 story 1: privacy, terms and contact pages, linked from every page (R23)."""
from django.test import TestCase, override_settings
from django.urls import reverse

from rentals.models import Car
from rentals.samples import create_sample_office

from .helpers import PinnedTodayMixin, car_list_url
from .test_office_login import office_with_user


class LegalPagesTests(PinnedTodayMixin, TestCase):
    def test_three_pages_exist_and_say_they_are_drafts(self):
        for name, heading in (("privacy", "Privacy notice"), ("terms", "Terms of use"), ("contact", "Contact")):
            page = self.client.get(reverse(name))
            self.assertContains(page, f"<h1>{heading}</h1>", html=True)
        for name in ("privacy", "terms"):
            self.assertContains(self.client.get(reverse(name)), "Draft: this text is waiting for legal review.")

    @override_settings(LEGAL_TEXT_FINAL=True, CONTACT_EMAIL="hello@cars.example.com", SITE_OPERATOR="Saeed Cars")
    def test_final_text_hides_the_draft_note_and_shows_contact(self):
        page = self.client.get(reverse("privacy"))
        self.assertNotContains(page, "Draft:")
        self.assertContains(page, "hello@cars.example.com")
        self.assertContains(page, "Saeed Cars")

    def test_every_page_links_all_three(self):
        create_sample_office()
        car = Car.objects.first()
        office = office_with_user("o@example.com")
        urls = [reverse("search"), car_list_url(), reverse("reserve", args=[car.pk]) + "?pickup_date=2026-12-04&return_date=2026-12-06",
                reverse("office:apply"), reverse("office:login"), reverse("privacy")]
        for url in urls:
            page = self.client.get(url)
            for name in ("privacy", "terms", "contact"):
                self.assertContains(page, f'href="{reverse(name)}"', msg_prefix=url)
        self.client.force_login(office.user)
        self.assertContains(self.client.get(reverse("office:home")), f'href="{reverse("privacy")}"')

    def test_booking_form_shows_the_privacy_line_before_reserve(self):
        create_sample_office()
        car = Car.objects.first()
        page = self.client.get(reverse("reserve", args=[car.pk]) + "?pickup_date=2026-12-04&return_date=2026-12-06")
        html = page.content.decode()
        self.assertLess(html.index("privacy notice"), html.index(">Reserve</button>"))

    def test_offices_can_find_their_way_in_from_the_home_page(self):
        page = self.client.get(reverse("search"))
        self.assertContains(page, "Do you run a rental office in Istanbul?")
        self.assertContains(page, f'href="{reverse("office:login")}">Office login</a>')
        self.assertContains(page, f'href="{reverse("office:apply")}">List your cars</a>')
        login = self.client.get(reverse("office:login"))
        self.assertContains(login, f'href="{reverse("office:apply")}"')

