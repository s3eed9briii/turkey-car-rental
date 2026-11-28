"""Story 3: every tourist page uses the Taxi Signal base design."""
from django.contrib.staticfiles import finders
from django.test import TestCase

from .helpers import car_list_url


class BaseDesignTests(TestCase):
    """Story 3: every tourist page uses the Taxi Signal base design."""

    def test_car_list_uses_the_base_template(self):
        response = self.client.get(car_list_url())
        self.assertTemplateUsed(response, "rentals/base.html")

    def test_header_has_wordmark_link_and_hidden_pixel_car(self):
        response = self.client.get(car_list_url())
        # html=True compares parsed HTML, so attribute order or spacing doesn't matter,
        # and it proves the wordmark text sits inside the link.
        self.assertContains(
            response,
            '<a class="wordmark" href="/">'
            '<span class="car-mark" aria-hidden="true"><i></i></span>'
            "Istanbul Car Rental</a>",
            html=True,
        )

    def test_page_links_the_stylesheet_and_django_finds_it(self):
        response = self.client.get(car_list_url())
        self.assertContains(response, 'href="/static/rentals/site.css"')
        self.assertIsNotNone(finders.find("rentals/site.css"))

    def test_stylesheet_defines_the_taxi_signal_colours(self):
        css_path = finders.find("rentals/site.css")
        self.assertIsNotNone(css_path, "rentals/site.css is missing")
        with open(css_path, encoding="utf-8") as css_file:
            css = css_file.read()
        for colour in ("#F4C400", "#1D1F22", "#F8F7F3"):
            self.assertIn(colour, css)
