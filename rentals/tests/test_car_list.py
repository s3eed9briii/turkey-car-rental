"""Stories 5 and 6: which cars are free, and the prices, terms and photo slots on each card."""
from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from rentals.models import Car, Reservation

from .helpers import SampleCarsMixin, FRI_4, MON_7, SAT_5, SUN_6, PinnedTodayMixin


class CarAvailabilityTests(SampleCarsMixin, PinnedTodayMixin, TestCase):
    """Dates are 4 -> 6 Dec 2026, with "today" pinned to 1 Dec so they stay in the future."""

    def setUp(self):
        super().setUp()  # PinnedTodayMixin: today is 1 Dec 2026
        self.corolla = Car.objects.get(name="Toyota Corolla")

    def reserve(self, car, pickup, return_date):
        Reservation.objects.create(
            car=car, pickup_date=pickup, return_date=return_date,
            name="Ben", email="ben@example.com", total_try=1, total_usd=1,
        )

    def get_list(self, pickup=FRI_4, return_date=SUN_6):
        return self.client.get(
            reverse("car_list"),
            {"pickup_date": pickup.isoformat(), "return_date": return_date.isoformat()},
        )

    def unavailable_names(self, response):
        return [car.name for car in response.context["cars"] if not car.available]

    def cards(self, response):
        """The rendered HTML of each car card, keyed by car name."""
        page = response.content.decode()
        chunks = page.split('<li class="car-card')[1:]
        return {car.name: chunk for car in Car.objects.all() for chunk in chunks if f"<h2>{car.name}</h2>" in chunk}

    def assert_free_card(self, html):
        self.assertIn('class="status-dot"', html)
        self.assertIn("Available", html)
        self.assertIn("Rent now", html)
        self.assertIn(">Details</a>", html)
        self.assertNotIn("disabled", html)
        self.assertNotIn("car-card-unavailable", html)

    def assert_taken_card(self, html):
        self.assertIn("car-card-unavailable", html)
        self.assertIn("disabled", html)
        self.assertIn('<p class="unavailable-message">Not available for these dates</p>', html)
        self.assertIn("status-unavailable", html)  # a red "Not available" pill
        self.assertNotIn(">Available<", html)

    def test_no_bookings_means_every_car_is_available(self):
        response = self.get_list()
        self.assertEqual(self.unavailable_names(response), [])
        cards = self.cards(response)
        self.assertEqual(len(cards), 5)
        for html in cards.values():
            self.assert_free_card(html)

    def test_booked_car_is_greyed_with_message_and_disabled_reserve(self):
        self.reserve(self.corolla, SAT_5, MON_7)
        response = self.get_list()
        self.assertEqual(self.unavailable_names(response), ["Toyota Corolla"])
        cards = self.cards(response)
        self.assert_taken_card(cards["Toyota Corolla"])
        self.assertIn('aria-label="Toyota Corolla, not available for these dates"', cards["Toyota Corolla"])
        for name, html in cards.items():
            if name != "Toyota Corolla":
                self.assert_free_card(html)

    def test_booking_ending_on_pickup_day_does_not_block_the_car(self):
        self.reserve(self.corolla, date(2026, 12, 1), FRI_4)
        self.assertEqual(self.unavailable_names(self.get_list()), [])

    def test_every_car_booked_greys_all_with_no_extra_message(self):
        for car in Car.objects.all():
            self.reserve(car, FRI_4, SUN_6)
        response = self.get_list()
        cards = self.cards(response)
        self.assertEqual(len(cards), 5)
        for html in cards.values():
            self.assert_taken_card(html)
        # The only "Not available" text is the 5 card messages: no extra banner.
        self.assertContains(response, "Not available for these dates", count=5)

    def test_summary_shows_dates_and_days(self):
        response = self.get_list()
        self.assertContains(response, "All of Istanbul")
        self.assertContains(response, "Fri 4 Dec")
        self.assertContains(response, "Sun 6 Dec")
        self.assertContains(response, '<p class="trip-days">2 days</p>', html=True)

    def test_one_day_rental_says_1_day(self):
        response = self.get_list(FRI_4, SAT_5)
        self.assertContains(response, '<p class="trip-days">1 day</p>', html=True)

    def test_change_dates_opens_search_with_dates_filled_in(self):
        response = self.get_list()
        url = response.context["change_dates_url"]
        self.assertContains(response, f'href="{url.replace("&", "&amp;")}"')
        search_page = self.client.get(url)
        self.assertEqual(search_page.status_code, 200)
        self.assertTemplateUsed(search_page, "rentals/search.html")
        self.assertContains(search_page, 'value="2026-12-04"')
        self.assertContains(search_page, 'value="2026-12-06"')
        self.assertNotContains(search_page, "field-error")


@override_settings(TRY_PER_USD=Decimal("43"))
class CarCardPriceTests(SampleCarsMixin, PinnedTodayMixin, TestCase):
    def get_list(self, pickup=FRI_4, return_date=SUN_6):
        return self.client.get(
            reverse("car_list"),
            {"pickup_date": pickup.isoformat(), "return_date": return_date.isoformat()},
        )

    def corolla_card(self, response):
        page = response.content.decode()
        start = page.index("<h2>Toyota Corolla</h2>")
        return page[page.rindex('<li class="car-card', 0, start): page.index("</li>", page.index("</dl>", start))]

    def test_two_day_prices_in_try_and_usd(self):
        card = self.corolla_card(self.get_list())
        self.assertIn("1,450 <small>TRY / day</small>", card)
        self.assertIn("≈ $34", card)  # 1,450 / 43 = 33.7
        self.assertIn("Total · 2 days", card)
        self.assertIn("2,900 <small>TRY</small>", card)
        self.assertIn("≈ $67", card)  # 2,900 / 43 = 67.4

    def test_one_day_total_equals_daily_rate(self):
        card = self.corolla_card(self.get_list(FRI_4, SAT_5))
        self.assertIn("Total · 1 day<", card)
        self.assertEqual(card.count("1,450 <small>TRY"), 2)  # daily rate and total

    @override_settings(TRY_PER_USD=Decimal("50"))
    def test_usd_follows_the_rate_setting(self):
        card = self.corolla_card(self.get_list())
        self.assertIn("≈ $29", card)  # 1,450 / 50 = 29
        self.assertIn("≈ $58", card)  # 2,900 / 50 = 58

    def test_usd_note_appears_once(self):
        self.assertContains(self.get_list(), "Prices in USD are approximate.", count=1)

    def test_terms_are_labelled_rows(self):
        card = self.corolla_card(self.get_list())
        self.assertIn('<p class="label">Terms</p>', card)
        self.assertIn("<dt>Deposit</dt><dd>5,000 TRY</dd>", card)
        self.assertIn("<dt>Fuel</dt><dd>Full-to-full</dd>", card)
        self.assertIn("<dt>Mileage</dt><dd>Unlimited</dd>", card)
        self.assertIn("<dt>Included</dt><dd>Basic insurance</dd>", card)

    def test_every_card_has_a_hidden_photo_slot(self):
        self.assertContains(self.get_list(), '<div class="photo-slot" aria-hidden="true">', count=5)
        self.assertContains(self.get_list(), 'class="placeholder-car"', count=5)  # the grey car

    def test_unavailable_card_keeps_prices_and_terms(self):
        Reservation.objects.create(
            car=Car.objects.get(name="Toyota Corolla"), pickup_date=SAT_5, return_date=MON_7,
            name="Ben", email="ben@example.com", total_try=1, total_usd=1,
        )
        card = self.corolla_card(self.get_list())
        self.assertIn("car-card-unavailable", card)
        self.assertIn('class="photo-slot"', card)
        self.assertIn("2,900 <small>TRY</small>", card)
        self.assertIn("<dt>Deposit</dt><dd>5,000 TRY</dd>", card)
