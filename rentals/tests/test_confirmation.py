"""Story 8: the confirmation page."""
from decimal import Decimal

from django.contrib.staticfiles import finders
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from rentals.models import Car, Reservation

from .helpers import SampleCarsMixin, PinnedTodayMixin


@override_settings(TRY_PER_USD=Decimal("43"))
class ConfirmationPageTests(SampleCarsMixin, PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # PinnedTodayMixin: today is 1 Dec 2026
        corolla = Car.objects.get(name="Toyota Corolla")
        url = f"{reverse('reserve', args=[corolla.id])}?pickup_date=2026-12-04&return_date=2026-12-06"
        booked = self.client.post(url, {"name": "Anna Becker", "email": "anna@example.com", "shown_total_try": "2900"})
        # Make sure the booking really happened, so every test below starts from it.
        self.assertRedirects(booked, reverse("confirmation"), fetch_redirect_response=False)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_page_shows_the_saved_booking(self):
        response = self.client.get(reverse("confirmation"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Your reservation is saved</h1>", html=True)
        self.assertContains(response, "Here are the details of your booking.")
        for label, value in (
            ("Car", "Toyota Corolla · Automatic"),
            ("Pickup", "Fri 4 Dec · Istanbul"),
            ("Return", "Sun 6 Dec · Istanbul"),
            ("Name", "Anna Becker"),
            ("Email", "anna@example.com"),
        ):
            self.assertContains(response, f'<div><dt class="label">{label}</dt><dd>{value}</dd></div>', html=True)
        self.assertContains(response, "Total · 2 days")
        self.assertContains(response, "2,900 TRY · ≈ $67")
        self.assertContains(response, "Prices in USD are approximate.")
        self.assertContains(response, "No payment needed now. Pay the office when you collect the car.")
        self.assertContains(response, '<div class="stamp-box" aria-hidden="true">')
        self.assertContains(response, '<div class="photo-slot photo-slot-small" aria-hidden="true">')
        self.assertContains(response, 'class="placeholder-car"')

    def test_reload_shows_the_same_page_and_books_nothing_more(self):
        first = self.client.get(reverse("confirmation"))
        second = self.client.get(reverse("confirmation"))
        self.assertEqual(first.content, second.content)
        self.assertEqual(Reservation.objects.count(), 1)

    @override_settings(TRY_PER_USD=Decimal("50"))
    def test_later_rate_change_keeps_the_stored_total(self):
        response = self.client.get(reverse("confirmation"))
        self.assertContains(response, "2,900 TRY · ≈ $67")  # not ≈ $58

    def test_another_browser_sees_no_booking(self):
        # A visitor without Anna's session is sent to Search, never shown her booking.
        response = Client().get(reverse("confirmation"))
        self.assertRedirects(response, reverse("search"))

    def test_stamp_plays_once_and_respects_reduced_motion(self):
        with open(finders.find("rentals/site.css"), encoding="utf-8") as css_file:
            css = css_file.read()
        stamp_rule = css[css.index(".stamp {"): css.index("}", css.index(".stamp {"))]
        self.assertIn("animation-iteration-count: 1", stamp_rule)
        self.assertIn("animation-duration: 0.4s", stamp_rule)
        self.assertIn("steps(", stamp_rule)
        # The three stepped frames, then the resting frame.
        keyframes = css[css.index("@keyframes stamp {"): css.index("@media (prefers-reduced-motion")]
        for frame in ("scale(2.2)", "scale(1.6)", "scale(0.85)", "100%  { transform: scale(1); opacity: 1; }".replace("  ", " ")):
            self.assertIn(frame, keyframes.replace("  ", " "))
        # Inside the reduced-motion block: no animation, final frame shown.
        start = css.index("@media (prefers-reduced-motion: reduce)")
        block = css[start: css.index("\n}", start)]
        self.assertIn(".stamp { animation: none; transform: none; opacity: 1; }", block)
