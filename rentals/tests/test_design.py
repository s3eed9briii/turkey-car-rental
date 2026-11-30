"""Every tourist page uses the Graphite & Lime base design."""
import re

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from .helpers import car_list_url


def read_css():
    css_path = finders.find("rentals/site.css")
    assert css_path, "rentals/site.css is missing"
    with open(css_path, encoding="utf-8") as css_file:
        return css_file.read()


class BaseDesignTests(TestCase):
    """Every tourist page uses the Graphite & Lime base design."""

    def test_car_list_uses_the_base_template(self):
        response = self.client.get(car_list_url())
        self.assertTemplateUsed(response, "rentals/base.html")

    def test_header_has_the_rota_logo_and_its_name(self):
        response = self.client.get(car_list_url())
        html = response.content.decode()
        start = html.index('<a class="wordmark" href="/account/"')
        link = html[start:html.index("</a>", start)]
        self.assertIn('<svg class="logo logo-tile"', link)  # the wheel tile, like the app icon
        self.assertIn('aria-hidden="true"', link)
        self.assertIn('<span class="visually-hidden">Rota · My account</span>', link)  # the name for screen readers

    def test_page_links_the_stylesheet_and_django_finds_it(self):
        response = self.client.get(car_list_url())
        self.assertContains(response, 'href="/static/rentals/site.css?v=')  # versioned: phones fetch updates at once
        self.assertIsNotNone(finders.find("rentals/site.css"))

    def test_stylesheet_defines_the_graphite_and_lime_colours(self):
        css = read_css()
        for colour in ("#23272B", "#B5D334", "#F5F6F4"):
            self.assertIn(colour, css)
        self.assertNotIn("#F4C400", css)  # Taxi Signal yellow is gone
        # Lime is a signal only (header rule, tags), never a text colour.
        self.assertNotRegex(css, r"(?<![-\w])color:\s*(var\(--accent\)|#B5D334)")

    def test_fonts_are_self_hosted(self):
        css = read_css()
        self.assertNotIn("fonts.googleapis.com", css)
        urls = re.findall(r'url\("([^"]+\.woff2)"\)', css)
        self.assertEqual(len(urls), 2)
        for url in urls:  # each @font-face URL, relative to site.css, points at a real file
            self.assertIsNotNone(finders.find("rentals/" + url), url)

    def test_every_page_has_the_rota_favicon(self):
        response = self.client.get(car_list_url())
        self.assertContains(response, 'rel="icon" href="/static/rentals/favicon.svg"')
        self.assertIsNotNone(finders.find("rentals/favicon.svg"))

    def test_date_fields_use_rotas_calendar(self):
        response = self.client.get("/")
        self.assertContains(response, 'src="/static/rentals/calendar.js?v=')
        self.assertContains(response, "data-calendar", count=2)  # pickup and return
        self.assertIsNotNone(finders.find("rentals/calendar.js"))

    def test_the_font_is_plus_jakarta_sans_with_turkish_letters(self):
        css = read_css()
        self.assertIn('"Plus Jakarta Sans"', css)
        self.assertIn("plus-jakarta-sans-latin-ext.woff2", css)  # ş, ğ, İ

    def test_rota_can_be_installed_as_an_app(self):
        import json
        page = self.client.get("/")
        self.assertContains(page, 'rel="manifest" href="/static/rentals/manifest.webmanifest"')
        self.assertContains(page, 'rel="apple-touch-icon"')
        with open(finders.find("rentals/manifest.webmanifest"), encoding="utf-8") as f:
            manifest = json.load(f)
        self.assertEqual((manifest["short_name"], manifest["display"]), ("Rota", "standalone"))
        for icon in manifest["icons"]:
            self.assertIsNotNone(finders.find("rentals/" + icon["src"]), icon["src"])

    def test_welcome_animation_only_on_the_home_page(self):
        self.assertContains(self.client.get("/"), 'id="splash"')
        self.assertNotContains(self.client.get(reverse("privacy")), 'id="splash"')
