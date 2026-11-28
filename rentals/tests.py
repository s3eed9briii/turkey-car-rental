import threading
import time
from datetime import date, datetime, timedelta
from datetime import timezone as dt_timezone
from decimal import Decimal
from unittest import mock

from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import booking
from .booking import BookingUnavailable, create_reservation
from .models import Car, Reservation
from .pricing import rental_days, trip_total_try, try_to_usd


def car_list_url(days_ahead=1, length=2):
    """The car list for valid future dates (it needs dates since story 4)."""
    pickup = timezone.localdate() + timedelta(days=days_ahead)
    return_date = pickup + timedelta(days=length)
    return f"{reverse('car_list')}?pickup_date={pickup}&return_date={return_date}"


class SampleCarsTests(TestCase):
    """The test database is built by running all migrations, so the seed runs too."""

    def test_fresh_database_has_exactly_five_cars(self):
        self.assertEqual(Car.objects.count(), 5)

    def test_running_migrate_again_does_not_add_cars(self):
        call_command("migrate", verbosity=0)
        self.assertEqual(Car.objects.count(), 5)

    def test_deposit_shows_thousands_separator(self):
        car = Car.objects.get(name="Toyota Corolla")
        self.assertEqual(car.deposit_display(), "5,000 TRY")


class CarListPageTests(TestCase):
    def test_car_list_shows_every_car_with_its_four_terms(self):
        response = self.client.get(car_list_url())
        self.assertEqual(response.status_code, 200)
        page = response.content.decode()
        for car in Car.objects.all():
            self.assertContains(response, car.name)
            # This car's own card holds its four terms as term/value rows.
            card = page[page.index(f"<h2>{car.name}</h2>"):]
            card = card[: card.index("</dl>")]
            for term, value in (
                ("Deposit", car.deposit_display()),
                ("Fuel", car.fuel_policy),
                ("Mileage", car.mileage_limit),
                ("Included", car.included),
            ):
                self.assertIn(f"<dt>{term}</dt><dd>{value}</dd>", card)

    def test_cars_appear_in_seed_order(self):
        response = self.client.get(car_list_url())
        page = response.content.decode()
        # The order the seed migration adds them in, written out on purpose.
        seed_order = ["Toyota Corolla", "Renault Clio", "Hyundai i20", "Fiat Egea", "Dacia Duster"]
        positions = [page.index(name) for name in seed_order]
        self.assertEqual(positions, sorted(positions))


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


# ---- Story 2: the booking rule and prices ----
FRI_4 = date(2026, 12, 4)
SAT_5 = date(2026, 12, 5)
SUN_6 = date(2026, 12, 6)
MON_7 = date(2026, 12, 7)
TUE_8 = date(2026, 12, 8)


@override_settings(TRY_PER_USD=Decimal("43"))
class PricingTests(TestCase):
    def test_rental_days_counts_days_between_pickup_and_return(self):
        # Mon 7 Dec -> Thu 10 Dec is 3 days.
        self.assertEqual(rental_days(MON_7, date(2026, 12, 10)), 3)

    def test_trip_total_is_daily_rate_times_days(self):
        corolla = Car.objects.get(name="Toyota Corolla")  # 1,450 TRY a day
        self.assertEqual(trip_total_try(corolla, FRI_4, SUN_6), 2900)

    def test_usd_is_whole_dollars_rounded_half_up(self):
        self.assertEqual(try_to_usd(1450), 34)  # 33.72 -> 34
        self.assertEqual(try_to_usd(2900), 67)  # 67.44 -> 67
        with override_settings(TRY_PER_USD=Decimal("2")):
            self.assertEqual(try_to_usd(21), 11)  # exactly 10.5 -> 11

    @override_settings(TRY_PER_USD=Decimal("50"))
    def test_usd_uses_the_rate_setting(self):
        self.assertEqual(try_to_usd(1000), 20)


@override_settings(TRY_PER_USD=Decimal("43"))
class BookingRuleTests(TestCase):
    def setUp(self):
        self.corolla = Car.objects.get(name="Toyota Corolla")
        self.clio = Car.objects.get(name="Renault Clio")

    def book(self, car, pickup, return_date):
        return create_reservation(car, pickup, return_date, "Anna", "anna@example.com")

    def test_free_car_is_saved_with_its_totals(self):
        reservation = self.book(self.corolla, FRI_4, SUN_6)
        self.assertEqual(reservation.total_try, 2900)
        self.assertEqual(reservation.total_usd, 67)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_overlapping_booking_is_refused_and_nothing_saved(self):
        self.book(self.corolla, FRI_4, SUN_6)
        with self.assertRaises(BookingUnavailable):
            self.book(self.corolla, SAT_5, MON_7)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_booking_inside_another_is_refused(self):
        self.book(self.corolla, FRI_4, TUE_8)
        with self.assertRaises(BookingUnavailable):
            self.book(self.corolla, SAT_5, SUN_6)

    def test_back_to_back_booking_is_allowed(self):
        self.book(self.corolla, FRI_4, SUN_6)
        self.book(self.corolla, SUN_6, TUE_8)  # starts on the other's return day
        self.assertEqual(Reservation.objects.count(), 2)

    def test_same_dates_on_another_car_are_allowed(self):
        self.book(self.corolla, FRI_4, SUN_6)
        self.book(self.clio, FRI_4, SUN_6)
        self.assertEqual(Reservation.objects.count(), 2)

    def test_return_on_or_before_pickup_is_refused(self):
        for return_date in (FRI_4, date(2026, 12, 3)):
            with self.assertRaises(ValueError):
                self.book(self.corolla, FRI_4, return_date)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_rate_change_leaves_saved_totals_unchanged(self):
        reservation = self.book(self.corolla, FRI_4, SUN_6)
        with override_settings(TRY_PER_USD=Decimal("50")):
            reservation.refresh_from_db()
            self.assertEqual(reservation.total_try, 2900)  # still the price Anna saw
            self.assertEqual(reservation.total_usd, 67)
            self.assertEqual(try_to_usd(2900), 58)  # new quotes use the new rate


@override_settings(TRY_PER_USD=Decimal("43"))
class SimultaneousBookingTests(TransactionTestCase):
    """Two people book the same car for the same dates at the same moment."""

    # TransactionTestCase empties tables after each test; this puts the seeded cars back.
    serialized_rollback = True

    def test_only_one_of_two_simultaneous_bookings_is_saved(self):
        corolla = Car.objects.get(name="Toyota Corolla")
        start_together = threading.Barrier(2)
        results = []
        real_try_to_usd = booking.try_to_usd

        def slow_try_to_usd(amount):
            # Widen the gap between "check" and "save", where a race would happen.
            time.sleep(0.3)
            return real_try_to_usd(amount)

        def tourist(name):
            try:
                start_together.wait()
                create_reservation(corolla, FRI_4, SUN_6, name, f"{name}@example.com")
                results.append("saved")
            except BookingUnavailable:
                results.append("refused")
            except Exception as error:  # e.g. "database is locked": show it in the failure
                results.append(f"error: {error!r}")
            finally:
                connection.close()  # each thread has its own database connection

        with mock.patch.object(booking, "try_to_usd", slow_try_to_usd):
            threads = [threading.Thread(target=tourist, args=(n,)) for n in ("anna", "ben")]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

        self.assertEqual(sorted(results), ["refused", "saved"])
        self.assertEqual(Reservation.objects.count(), 1)


# ---- Story 4: search Istanbul by dates ----
def error_under(field, message):
    """The exact error paragraph the template renders under one field."""
    return f'<p class="field-error" id="id_{field}-error">{message}</p>'


class SearchPageTests(TestCase):
    def search(self, pickup, return_date):
        return self.client.get(
            reverse("search"),
            {"city": "istanbul", "pickup_date": pickup, "return_date": return_date},
        )

    def setUp(self):
        self.today = timezone.localdate()

    def test_home_page_is_search_with_istanbul_and_empty_dates(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "rentals/search.html")
        self.assertContains(response, "Find a car for your trip")
        self.assertContains(response, '<option value="istanbul" selected>Istanbul</option>', html=True)
        self.assertContains(response, "Istanbul is our only city for now.")
        self.assertContains(response, "Search cars")
        self.assertContains(response, "How it works")
        self.assertContains(response, "Pick your dates, choose a car, and reserve. No payment is needed to reserve.")
        self.assertNotContains(response, "field-error")

    def test_unrelated_query_parameters_show_no_errors(self):
        response = self.client.get("/", {"utm_source": "portfolio"})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "field-error")

    def test_valid_search_goes_to_car_list_with_both_dates(self):
        tomorrow = self.today + timedelta(days=1)
        response = self.search(self.today.isoformat(), tomorrow.isoformat())
        self.assertRedirects(
            response,
            f"{reverse('car_list')}?pickup_date={self.today}&return_date={tomorrow}",
        )

    def test_past_pickup_shows_error_and_keeps_dates(self):
        yesterday = (self.today - timedelta(days=1)).isoformat()
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        response = self.search(yesterday, tomorrow)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please pick a pickup date from today onwards")
        self.assertContains(response, f'value="{yesterday}"')
        self.assertContains(response, f'value="{tomorrow}"')

    def test_return_on_or_before_pickup_shows_error(self):
        for return_date in (self.today, self.today - timedelta(days=1)):
            response = self.search(self.today.isoformat(), return_date.isoformat())
            self.assertContains(response, "Please pick a return date after the pickup date")

    def test_missing_dates_show_friendly_errors_under_their_fields(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        cases = [
            (("", ""), ["pickup_date", "return_date"]),
            (("", tomorrow), ["pickup_date"]),
            ((self.today.isoformat(), ""), ["return_date"]),
        ]
        messages = {"pickup_date": "Please pick a pickup date", "return_date": "Please pick a return date"}
        for (pickup, return_date), failing in cases:
            response = self.search(pickup, return_date)
            for field, message in messages.items():
                if field in failing:
                    self.assertContains(response, error_under(field, message), html=True)
                else:
                    self.assertNotContains(response, f'id="id_{field}-error"')

    def test_malformed_dates_show_the_friendly_copy(self):
        response = self.search("2026-13-40", "x")
        self.assertContains(response, error_under("pickup_date", "Please pick a pickup date"), html=True)
        self.assertContains(response, error_under("return_date", "Please pick a return date"), html=True)
        self.assertNotContains(response, "Enter a valid date")

    def autofocused_field(self, response):
        """Name of the one input that has autofocus (None if none)."""
        page = response.content.decode()
        self.assertLessEqual(page.count("autofocus"), 1)
        if "autofocus" not in page:
            return None
        before = page[: page.index("autofocus")]
        return "pickup_date" if before.rfind('name="pickup_date"') > before.rfind('name="return_date"') else "return_date"

    def test_error_is_linked_to_its_field_and_focused(self):
        yesterday = (self.today - timedelta(days=1)).isoformat()
        response = self.search(yesterday, (self.today + timedelta(days=1)).isoformat())
        self.assertContains(response, 'aria-describedby="id_pickup_date-error"')
        self.assertEqual(self.autofocused_field(response), "pickup_date")

    def test_only_return_failing_focuses_return(self):
        response = self.search(self.today.isoformat(), self.today.isoformat())
        self.assertContains(response, 'aria-describedby="id_return_date-error"')
        self.assertEqual(self.autofocused_field(response), "return_date")

    def test_both_failing_focuses_pickup_only(self):
        response = self.search("", "")
        self.assertEqual(self.autofocused_field(response), "pickup_date")

    def test_city_other_than_istanbul_shows_why(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        response = self.client.get(
            reverse("search"),
            {"city": "paris", "pickup_date": self.today.isoformat(), "return_date": tomorrow},
        )
        self.assertContains(response, error_under("city", "Istanbul is our only city for now."), html=True)

    def test_today_is_istanbul_today_not_utc(self):
        # 22:30 UTC on 3 Dec is already 01:30 on 4 Dec in Istanbul.
        late_utc = datetime(2026, 12, 3, 22, 30, tzinfo=dt_timezone.utc)
        with mock.patch("django.utils.timezone.now", return_value=late_utc):
            refused = self.search("2026-12-03", "2026-12-05")
            allowed = self.search("2026-12-04", "2026-12-05")
        self.assertContains(refused, "Please pick a pickup date from today onwards")
        self.assertEqual(allowed.status_code, 302)


class CarListNeedsDatesTests(TestCase):
    def test_car_list_without_dates_goes_back_to_search(self):
        response = self.client.get(reverse("car_list"))
        self.assertRedirects(response, reverse("search"))

    def test_car_list_with_bad_dates_shows_their_errors_on_search(self):
        today = timezone.localdate()
        response = self.client.get(
            reverse("car_list"),
            {"pickup_date": today.isoformat(), "return_date": today.isoformat()},
            follow=True,
        )
        self.assertTemplateUsed(response, "rentals/search.html")
        self.assertContains(response, "Please pick a return date after the pickup date")


# ---- Story 5: the car list shows which cars are free ----
class CarAvailabilityTests(TestCase):
    """Dates are 4 -> 6 Dec 2026, with "today" pinned to 1 Dec so they stay in the future."""

    def setUp(self):
        patcher = mock.patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1))
        patcher.start()
        self.addCleanup(patcher.stop)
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
        self.assertIn("Reserve", html)
        self.assertNotIn("disabled", html)
        self.assertNotIn("car-card-unavailable", html)

    def assert_taken_card(self, html):
        self.assertIn("car-card-unavailable", html)
        self.assertIn("disabled", html)
        self.assertIn('<p class="unavailable-message">Not available for these dates</p>', html)
        self.assertNotIn("status-dot", html)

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
        self.assertContains(response, "Istanbul · Your dates")
        self.assertContains(response, "Fri 4 Dec → Sun 6 Dec")
        self.assertContains(response, '<span class="tag">2 days</span>', html=True)

    def test_one_day_rental_says_1_day(self):
        response = self.get_list(FRI_4, SAT_5)
        self.assertContains(response, '<span class="tag">1 day</span>', html=True)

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


# ---- Story 6: prices, terms and photo slots on the cards ----
@override_settings(TRY_PER_USD=Decimal("43"))
class CarCardPriceTests(TestCase):
    def setUp(self):
        patcher = mock.patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1))
        patcher.start()
        self.addCleanup(patcher.stop)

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
        self.assertContains(self.get_list(), '<div class="photo-slot" aria-hidden="true"></div>', count=5)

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


# ---- Story 7: the booking form ----
@override_settings(TRY_PER_USD=Decimal("43"))
class BookingFormTests(TestCase):
    def setUp(self):
        patcher = mock.patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.corolla = Car.objects.get(name="Toyota Corolla")
        self.url = f"{reverse('reserve', args=[self.corolla.id])}?pickup_date=2026-12-04&return_date=2026-12-06"
        self.list_url = f"{reverse('car_list')}?pickup_date=2026-12-04&return_date=2026-12-06"

    def submit(self, name="Anna Becker", email="anna@example.com"):
        return self.client.post(self.url, {"name": name, "email": email})

    def autofocused_tag(self, response):
        """The one HTML start tag that carries autofocus."""
        page = response.content.decode()
        self.assertEqual(page.count("autofocus"), 1)
        at = page.index("autofocus")
        return page[page.rindex("<", 0, at): page.index(">", at)]

    def test_car_list_reserve_links_to_the_form_with_the_dates(self):
        response = self.client.get(self.list_url)
        self.assertContains(response, f'<a class="button" href="{self.url.replace("&", "&amp;")}">Reserve</a>', html=True)

    def test_open_form_shows_car_dates_and_total(self):
        response = self.client.get(self.url)
        self.assertContains(response, "<h1>Reserve Toyota Corolla</h1>", html=True)
        self.assertContains(response, "Fri 4 Dec · Istanbul")
        self.assertContains(response, "Sun 6 Dec · Istanbul")
        self.assertContains(response, "2,900 TRY · ≈ $67")
        self.assertContains(response, "Prices in USD are approximate.")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertNotContains(response, "field-error")
        self.assertNotContains(response, 'role="alert"')
        # Empty name and email to start with.
        self.assertContains(response, 'name="name"\n    id="id_name"\n    value=""')
        self.assertContains(response, 'name="email"\n    id="id_email"\n    value=""')

    def test_booking_saves_with_stored_totals_and_goes_to_confirmation(self):
        response = self.submit()
        self.assertRedirects(response, reverse("confirmation"))
        reservation = Reservation.objects.get()
        self.assertEqual(
            (reservation.car, reservation.pickup_date, reservation.return_date, reservation.name, reservation.email),
            (self.corolla, FRI_4, SUN_6, "Anna Becker", "anna@example.com"),
        )
        self.assertEqual((reservation.total_try, reservation.total_usd), (2900, 67))
        self.assertEqual(self.client.session["reservation_id"], reservation.id)

    def test_missing_name_keeps_email_and_saves_nothing(self):
        response = self.submit(name="   ")
        self.assertContains(response, error_under("name", "Please enter your name"), html=True)
        self.assertContains(response, 'value="anna@example.com"')
        self.assertIn('name="name"', self.autofocused_tag(response))
        self.assertEqual(Reservation.objects.count(), 0)

    def test_bad_email_keeps_name_and_saves_nothing(self):
        response = self.submit(email="anna@")
        self.assertContains(response, error_under("email", "Please enter a valid email"), html=True)
        self.assertContains(response, 'value="Anna Becker"')
        self.assertContains(response, 'aria-describedby="id_email-error"')
        self.assertIn('name="email"', self.autofocused_tag(response))
        self.assertEqual(Reservation.objects.count(), 0)

    def test_just_booked_keeps_details_shows_alert_and_saves_nothing(self):
        self.client.get(self.url)  # Anna opens the form while the car is free...
        create_reservation(self.corolla, SAT_5, MON_7, "Ben", "ben@example.com")  # ...Ben books first
        response = self.submit()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'role="alert"')
        self.assertContains(response, "These dates aren't available")
        self.assertContains(
            response,
            f'<a href="{self.list_url.replace("&", "&amp;")}">See other cars for these dates</a>',
            html=True,
        )
        self.assertContains(response, 'value="Anna Becker"')
        self.assertContains(response, 'value="anna@example.com"')
        self.assertEqual(Reservation.objects.count(), 1)  # only Ben's
        self.assertNotIn("reservation_id", self.client.session)
        # Focus goes to the alert, not to a field.
        self.assertIn('role="alert"', self.autofocused_tag(response))
        self.assertIn('tabindex="-1"', self.autofocused_tag(response))

    def test_opening_form_for_a_booked_car_shows_the_conflict(self):
        create_reservation(self.corolla, SAT_5, MON_7, "Ben", "ben@example.com")
        response = self.client.get(self.url)
        self.assertContains(response, 'role="alert"')
        self.assertContains(response, "These dates aren't available")
        self.assertContains(
            response,
            f'<a href="{self.list_url.replace("&", "&amp;")}">See other cars for these dates</a>',
            html=True,
        )
        self.assertContains(response, '<button type="submit" class="button" disabled>Reserve</button>', html=True)
        # Even a forced submit saves nothing.
        self.submit()
        self.assertEqual(Reservation.objects.count(), 1)

    def test_taken_car_with_a_field_error_shows_both(self):
        create_reservation(self.corolla, SAT_5, MON_7, "Ben", "ben@example.com")
        response = self.submit(name="")
        self.assertContains(response, "These dates aren't available")
        self.assertContains(response, "Please enter your name")

    def test_dates_expired_while_form_was_open_go_to_search_with_the_reason(self):
        response = self.client.post(
            f"{reverse('reserve', args=[self.corolla.id])}?pickup_date=2026-11-30&return_date=2026-12-02",
            {"name": "Anna", "email": "anna@example.com"},
            follow=True,
        )
        self.assertTemplateUsed(response, "rentals/search.html")
        self.assertContains(response, "Please pick a pickup date from today onwards")
        self.assertEqual(Reservation.objects.count(), 0)

    def test_form_without_valid_dates_goes_to_search(self):
        response = self.client.get(reverse("reserve", args=[self.corolla.id]))
        self.assertRedirects(response, reverse("search"))
        past = self.client.get(f"{reverse('reserve', args=[self.corolla.id])}?pickup_date=2026-11-20&return_date=2026-11-22")
        self.assertRedirects(past, f"{reverse('search')}?pickup_date=2026-11-20&return_date=2026-11-22")

    def test_unknown_car_is_not_found(self):
        response = self.client.get(f"{reverse('reserve', args=[999])}?pickup_date=2026-12-04&return_date=2026-12-06")
        self.assertEqual(response.status_code, 404)

    def test_confirmation_without_a_booking_in_this_browser_goes_to_search(self):
        self.assertRedirects(self.client.get(reverse("confirmation")), reverse("search"))

    def test_post_requires_csrf_token(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        response = strict.post(self.url, {"name": "Anna", "email": "anna@example.com"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Reservation.objects.count(), 0)


# ---- Story 8: the confirmation page ----
@override_settings(TRY_PER_USD=Decimal("43"))
class ConfirmationPageTests(TestCase):
    def setUp(self):
        patcher = mock.patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1))
        patcher.start()
        self.addCleanup(patcher.stop)
        corolla = Car.objects.get(name="Toyota Corolla")
        url = f"{reverse('reserve', args=[corolla.id])}?pickup_date=2026-12-04&return_date=2026-12-06"
        booked = self.client.post(url, {"name": "Anna Becker", "email": "anna@example.com"})
        # Make sure the booking really happened, so every test below starts from it.
        self.assertRedirects(booked, reverse("confirmation"), fetch_redirect_response=False)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_page_shows_the_saved_booking(self):
        response = self.client.get(reverse("confirmation"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Your reservation is saved</h1>", html=True)
        self.assertContains(response, "Here are the details of your booking request.")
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
        self.assertContains(response, "No payment needed now. We've saved your booking request.")
        self.assertContains(response, '<div class="stamp-box" aria-hidden="true">')
        self.assertContains(response, '<div class="photo-slot photo-slot-small" aria-hidden="true"></div>', html=True)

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
        from django.test import Client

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


# ---- Story 9: the owner sees all reservations in the admin ----
class OwnerAdminTests(TestCase):
    def setUp(self):
        patcher = mock.patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1))
        patcher.start()
        self.addCleanup(patcher.stop)
        from django.contrib.auth.models import User

        self.owner = User.objects.create_superuser("owner", "owner@example.com", "test-only-password")
        self.corolla = Car.objects.get(name="Toyota Corolla")
        self.reservation = create_reservation(self.corolla, FRI_4, SUN_6, "Anna Becker", "anna@example.com")
        self.list_url = reverse("admin:rentals_reservation_changelist")


    def test_logged_out_visitor_sees_only_the_login_page(self):
        for url in (reverse("admin:index"), self.list_url):
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('admin:login')}?next={url}")
        login_page = self.client.get(reverse("admin:login"))
        self.assertNotContains(login_page, "anna@example.com")

    def test_owner_sees_every_field_of_every_reservation_newest_first(self):
        create_reservation(Car.objects.get(name="Renault Clio"), SAT_5, MON_7, "Ben Ade", "ben@example.com")
        self.client.force_login(self.owner)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        changelist = response.context["cl"]
        self.assertEqual(
            list(changelist.list_display),
            ["action_checkbox", "car", "pickup_date", "return_date", "name", "email",
             "total_try", "total_usd", "created_at"],
        )
        # Newest first: Ben booked after Anna.
        self.assertEqual([r.name for r in changelist.result_list], ["Ben Ade", "Anna Becker"])
        # Each row's cells, read from the rendered table.
        for car, pickup, return_date, name, email, total_try, total_usd in (
            ("Toyota Corolla", "Dec. 4, 2026", "Dec. 6, 2026", "Anna Becker", "anna@example.com", "2900", "67"),
            ("Renault Clio", "Dec. 5, 2026", "Dec. 7, 2026", "Ben Ade", "ben@example.com", "2500", "58"),
        ):
            self.assertContains(response, f'<td class="field-pickup_date nowrap">{pickup}</td>', html=True)
            self.assertContains(response, f'<td class="field-return_date nowrap">{return_date}</td>', html=True)
            self.assertContains(response, f'<td class="field-name">{name}</td>', html=True)
            self.assertContains(response, f'<td class="field-email">{email}</td>', html=True)
            self.assertContains(response, f'<td class="field-total_try">{total_try}</td>', html=True)
            self.assertContains(response, f'<td class="field-total_usd">{total_usd}</td>', html=True)
            self.assertContains(response, car)
        self.assertContains(response, 'class="field-created_at nowrap"', count=2)

    def test_owner_cannot_add_or_edit_reservations(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("admin:rentals_reservation_add")).status_code, 403)
        change_url = reverse("admin:rentals_reservation_change", args=[self.reservation.id])
        # The detail page opens read-only (view permission), but a change is refused.
        self.assertEqual(self.client.get(change_url).status_code, 200)
        response = self.client.post(change_url, {"name": "Changed"})
        self.assertEqual(response.status_code, 403)
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.name, "Anna Becker")

    def test_deleting_a_reservation_frees_the_car(self):
        def corolla_available():
            response = self.client.get(reverse("car_list"), {"pickup_date": "2026-12-04", "return_date": "2026-12-06"})
            return next(car.available for car in response.context["cars"] if car.name == "Toyota Corolla")

        self.assertFalse(corolla_available())  # booked before the delete
        self.client.force_login(self.owner)
        delete_url = reverse("admin:rentals_reservation_delete", args=[self.reservation.id])
        response = self.client.post(delete_url, {"post": "yes"})
        self.assertRedirects(response, self.list_url)
        self.assertEqual(Reservation.objects.count(), 0)
        self.assertTrue(corolla_available())  # free again
