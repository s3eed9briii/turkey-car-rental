"""Story 4: searching Istanbul by dates, and the car list needing dates."""
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from unittest import mock

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .helpers import error_under


class SearchPageTests(TestCase):
    def search(self, pickup, return_date):
        return self.client.get(
            reverse("search"),
            {"district": "", "pickup_date": pickup, "return_date": return_date},
        )

    def setUp(self):
        self.today = timezone.localdate()

    def test_home_page_is_search_with_districts_and_empty_dates(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "rentals/search.html")
        self.assertContains(response, "Find a car for your trip")
        self.assertContains(response, '<option value="" selected>All of Istanbul</option>', html=True)
        self.assertContains(response, '<option value="pendik">Pendik (Sabiha Gökçen Airport)</option>', html=True)
        self.assertContains(response, "Where you'll collect the car in Istanbul. Airports included.")
        self.assertContains(response, "Search cars")
        self.assertContains(response, "Where and when?")
        self.assertContains(response, "Pick-up places")
        self.assertContains(response, "Popular cars")
        self.assertContains(response, "List your cars")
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

    def test_unknown_district_shows_why(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        response = self.client.get(
            reverse("search"),
            {"district": "paris", "pickup_date": self.today.isoformat(), "return_date": tomorrow},
        )
        self.assertContains(response, error_under("district", "Please choose a district from the list"), html=True)
        # The district select never takes focus; with only it failing, nothing does.
        self.assertNotContains(response, "autofocus")

    def test_a_district_search_carries_the_district_to_the_list(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        response = self.client.get(reverse("search"),
                                   {"district": "kadikoy", "pickup_date": self.today.isoformat(), "return_date": tomorrow})
        self.assertRedirects(response, f"{reverse('car_list')}?district=kadikoy&pickup_date={self.today}&return_date={tomorrow}")

    def test_today_is_istanbul_today_not_utc(self):
        # 22:30 UTC on 3 Dec is already 01:30 on 4 Dec in Istanbul.
        late_utc = datetime(2026, 12, 3, 22, 30, tzinfo=dt_timezone.utc)
        with mock.patch("django.utils.timezone.now", return_value=late_utc):
            refused = self.search("2026-12-03", "2026-12-05")
            allowed = self.search("2026-12-04", "2026-12-05")
        self.assertContains(refused, "Please pick a pickup date from today onwards")
        self.assertEqual(allowed.status_code, 302)


class CarListNeedsDatesTests(TestCase):
    def test_car_list_without_dates_shows_every_car_to_browse(self):
        from rentals.samples import create_sample_office
        create_sample_office()
        page = self.client.get(reverse("car_list"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "All cars")
        self.assertContains(page, "Toyota Corolla")
        self.assertContains(page, "Pick dates")
        self.assertNotContains(page, "Total ·")  # no dates, no total
        brand = self.client.get(reverse("car_list") + "?brand=Toyota&district=nowhere")
        self.assertContains(brand, "Toyota cars")
        self.assertNotContains(brand, "Renault Clio")

    def test_only_one_date_still_goes_back_to_search(self):
        response = self.client.get(reverse("car_list"), {"pickup_date": "2030-01-10"})
        self.assertEqual(response.status_code, 302)

    def test_car_page_quote_gives_price_and_availability(self):
        from rentals.samples import create_sample_office
        car = create_sample_office().cars.get(name="Toyota Corolla")
        url = reverse("car_quote", args=[car.pk])
        quote = self.client.get(url, {"pickup_date": "2030-01-10", "return_date": "2030-01-12"}).json()
        self.assertTrue(quote["ok"])
        self.assertTrue(quote["available"])
        self.assertEqual(quote["total"], "2,900 TRY")
        self.assertIn("2 days", quote["summary"])
        from rentals.booking import add_block
        from datetime import date
        add_block(car, date(2030, 1, 11), date(2030, 1, 11))
        taken = self.client.get(url, {"pickup_date": "2030-01-10", "return_date": "2030-01-12"}).json()
        self.assertFalse(taken["available"])
        self.assertEqual(taken["taken"], ["Closed by the office: Fri 11 Jan → Fri 11 Jan"])
        page = self.client.get(reverse("car_detail", args=[car.pk]), {"pickup_date": "2030-01-10", "return_date": "2030-01-12"})
        self.assertContains(page, "Closed by the office: Fri 11 Jan → Fri 11 Jan")
        self.assertContains(page, 'class="unavailable-badge"')
        bad = self.client.get(url, {"pickup_date": "2030-01-12", "return_date": "2030-01-10"}).json()
        self.assertFalse(bad["ok"])
        self.assertIn("return date", bad["error"])

    def test_car_list_with_bad_dates_shows_their_errors_on_search(self):
        today = timezone.localdate()
        response = self.client.get(
            reverse("car_list"),
            {"pickup_date": today.isoformat(), "return_date": today.isoformat()},
            follow=True,
        )
        self.assertTemplateUsed(response, "rentals/search.html")
        self.assertContains(response, "Please pick a return date after the pickup date")


class HomeScreenTests(TestCase):
    def test_home_shows_cars_on_rota_and_district_shortcuts(self):
        from rentals.samples import create_sample_office
        create_sample_office()
        page = self.client.get("/")
        self.assertContains(page, "Popular cars")
        self.assertContains(page, "Toyota Corolla")
        self.assertContains(page, "1,450 TRY")
        self.assertContains(page, 'href="/cars/?district=pendik"')

    def test_a_district_shortcut_fills_in_the_search(self):
        page = self.client.get("/", {"change": "1", "district": "kadikoy"})
        self.assertContains(page, '<option value="kadikoy" selected>Kadıköy</option>', html=True)
        self.assertNotContains(page, "field-error")

    def test_no_cars_yet_hides_the_strip(self):
        page = self.client.get("/")
        self.assertContains(page, "Cars appear here as soon as rental offices add them.")
        self.assertNotContains(page, 'class="car-tile"')


class MyTripsTests(TestCase):
    def setUp(self):
        from rentals.samples import create_sample_office
        from rentals.models import Car
        create_sample_office()
        self.car = Car.objects.get(name="Toyota Corolla")

    def book(self, client, pickup="2030-01-10", return_date="2030-01-12"):
        url = reverse("reserve", args=[self.car.pk]) + f"?pickup_date={pickup}&return_date={return_date}"
        return client.post(url, {"name": "Anna", "email": "anna@example.com", "shown_total_try": "2900"})

    def test_a_booking_made_here_shows_in_my_trips(self):
        self.book(self.client)
        page = self.client.get(reverse("account"))
        self.assertContains(page, "Toyota Corolla")
        self.assertContains(page, "Upcoming")
        from rentals.models import Reservation
        self.assertContains(page, reverse("booking", args=[Reservation.objects.get().cancel_token]))

    def test_another_phone_sees_nothing(self):
        from django.test import Client
        self.book(self.client)
        page = Client().get(reverse("account"))
        self.assertContains(page, "No trips yet")
        self.assertNotContains(page, "Toyota Corolla")

    def test_opening_the_email_link_adds_it_to_my_trips(self):
        from django.test import Client
        from rentals.models import Reservation
        self.book(Client())
        token = Reservation.objects.get().cancel_token
        self.client.get(reverse("booking", args=[token]))
        self.assertContains(self.client.get(reverse("account")), "Toyota Corolla")

    def test_old_trips_address_goes_to_my_account(self):
        self.assertRedirects(self.client.get("/trips/"), reverse("account"))

    def test_booking_saves_details_and_fills_the_next_booking_form(self):
        self.book(self.client)
        page = self.client.get(reverse("account"))
        self.assertContains(page, "anna@example.com")
        form = self.client.get(reverse("reserve", args=[self.car.pk]) + "?pickup_date=2030-02-10&return_date=2030-02-12")
        self.assertContains(form, 'value="Anna"')
        self.assertContains(form, 'value="anna@example.com"')

    def test_details_can_be_saved_and_removed(self):
        response = self.client.post(reverse("account"), {"name": "Lena", "email": "lena@example.com"})
        self.assertRedirects(response, reverse("account"))
        self.assertContains(self.client.get(reverse("account")), "lena@example.com")
        self.client.post(reverse("account"), {"action": "forget"})
        self.assertNotContains(self.client.get(reverse("account")), "lena@example.com")

    def test_bad_email_is_not_saved(self):
        page = self.client.post(reverse("account"), {"name": "Lena", "email": "nope"})
        self.assertContains(page, "Please enter a valid email")
        self.assertNotIn("my_details", self.client.session)

    def test_the_logo_refreshes_the_app(self):
        page = self.client.get(reverse("map"))
        self.assertContains(page, 'class="wordmark" href="/"')
        self.assertContains(page, "sessionStorage.removeItem('rota-splash')")  # the welcome plays again

    def test_the_menu_bar_is_on_tourist_pages(self):
        page = self.client.get("/")
        self.assertContains(page, 'class="tab-bar"')
        self.assertContains(page, f'href="{reverse("account")}"')


class MapTests(TestCase):
    def test_pins_for_districts_with_bookable_cars_only(self):
        from rentals.samples import create_sample_office
        from rentals.models import Office
        create_sample_office()  # Beyoğlu, 5 cars
        create_sample_office(name="Moda", email="m@example.com", district="kadikoy",
                             cars=[("Seat Leon", "Manual", 5, 1600, 5000, "F", "U", "I")])
        create_sample_office(name="Paused", email="p@example.com", district="sile", status=Office.Status.SUSPENDED)
        page = self.client.get(reverse("map"))
        points = page.context["map_points"]
        self.assertEqual({p["name"]: p["cars"] for p in points}, {"Beyoğlu (Taksim, Galata)": 5, "Kadıköy": 1})
        self.assertContains(page, 'id="map-points"')
        self.assertNotContains(page, "leaflet")  # our own drawn map: no map service
        self.assertContains(page, 'class="rota-map"')
        self.assertContains(page, 'aria-label="Kadıköy: 1 car"')  # each pin is a link, also without JavaScript

    def test_map_tab_uses_google_maps_when_there_is_a_key(self):
        from django.test import override_settings
        with override_settings(GOOGLE_MAPS_JS_KEY="test-key"):
            page = self.client.get(reverse("map"))
        self.assertContains(page, "https://maps.googleapis.com/maps/api/js?key=test-key")
        self.assertContains(page, 'id="google-map-full"')
        self.assertContains(page, 'id="map-points"')
        self.assertNotContains(page, 'class="rota-map"')
        with override_settings(GOOGLE_MAPS_JS_KEY="test-key"):
            page = self.client.get(reverse("map") + "?map=rota")  # Google refused the key
        self.assertNotContains(page, "maps.googleapis.com")
        with override_settings(GOOGLE_MAPS_JS_KEY=""):
            page = self.client.get(reverse("map"))
        self.assertNotContains(page, "maps.googleapis.com")
        self.assertContains(page, 'class="rota-map"')

    def test_brand_logo_or_first_letter(self):
        from rentals.templatetags.rentals_extras import brand_logo
        self.assertEqual(brand_logo("Toyota"), "/static/rentals/brands/toyota.svg")
        self.assertEqual(brand_logo("Škoda"), "/static/rentals/brands/skoda.svg")
        self.assertEqual(brand_logo("Citroën"), "/static/rentals/brands/citroen.svg")
        self.assertEqual(brand_logo("Hunada"), "")  # unknown brand: the tile shows "H"

    def test_home_has_a_map_card_and_the_menu_has_a_map_tab(self):
        page = self.client.get("/")
        self.assertContains(page, "Pick-up places")
        self.assertContains(page, f'href="{reverse("map")}"')
