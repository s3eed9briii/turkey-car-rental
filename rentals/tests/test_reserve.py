"""Story 7: the booking form."""
from decimal import Decimal

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from rentals.booking import create_reservation
from rentals.models import Car, Reservation

from .helpers import book, SampleCarsMixin, FRI_4, MON_7, SAT_5, SUN_6, PinnedTodayMixin, error_under


@override_settings(TRY_PER_USD=Decimal("43"))
class BookingFormTests(SampleCarsMixin, PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()  # PinnedTodayMixin: today is 1 Dec 2026
        self.corolla = Car.objects.get(name="Toyota Corolla")
        self.url = f"{reverse('reserve', args=[self.corolla.id])}?pickup_date=2026-12-04&return_date=2026-12-06"
        self.list_url = f"{reverse('car_list')}?pickup_date=2026-12-04&return_date=2026-12-06"

    def submit(self, name="Anna Becker", email="anna@example.com"):
        return self.client.post(self.url, {"name": name, "email": email, "shown_total_try": "2900"})

    def autofocused_tag(self, response):
        """The one HTML start tag that carries autofocus."""
        page = response.content.decode()
        self.assertEqual(page.count("autofocus"), 1)
        at = page.index("autofocus")
        return page[page.rindex("<", 0, at): page.index(">", at)]

    def test_car_list_reserve_links_to_the_form_with_the_dates(self):
        response = self.client.get(self.list_url)
        self.assertContains(response, f'<a class="button" href="{self.url.replace("&", "&amp;")}">Rent now</a>', html=True)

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
        book(self.corolla, SAT_5, MON_7, "Ben", "ben@example.com")  # ...Ben books first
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
        book(self.corolla, SAT_5, MON_7, "Ben", "ben@example.com")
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
        book(self.corolla, SAT_5, MON_7, "Ben", "ben@example.com")
        response = self.submit(name="")
        self.assertContains(response, "These dates aren't available")
        self.assertContains(response, "Please enter your name")
        # Only the alert takes focus, not the failing name field.
        self.assertIn('role="alert"', self.autofocused_tag(response))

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
        strict = Client(enforce_csrf_checks=True)
        response = strict.post(self.url, {"name": "Anna", "email": "anna@example.com"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Reservation.objects.count(), 0)

    @override_settings(
        ALLOWED_HOSTS=["saeed.pythonanywhere.com"],
        CSRF_TRUSTED_ORIGINS=["https://saeed.pythonanywhere.com"],
    )
    def test_booking_from_the_live_https_address_passes_the_form_check(self):
        # Like PythonAnywhere: the browser is on https://, Django only sees plain http.
        browser = Client(enforce_csrf_checks=True, HTTP_HOST="saeed.pythonanywhere.com")
        browser.get(self.url)  # sets the CSRF cookie
        token = browser.cookies["csrftoken"].value
        response = browser.post(
            self.url,
            {"name": "Anna", "email": "anna@example.com", "shown_total_try": "2900", "csrfmiddlewaretoken": token},
            HTTP_ORIGIN="https://saeed.pythonanywhere.com",
        )
        self.assertRedirects(response, reverse("confirmation"), fetch_redirect_response=False)
        self.assertEqual(Reservation.objects.count(), 1)

    @override_settings(ALLOWED_HOSTS=["saeed.pythonanywhere.com"], CSRF_TRUSTED_ORIGINS=[])
    def test_without_the_trusted_origin_the_live_form_would_be_refused(self):
        browser = Client(enforce_csrf_checks=True, HTTP_HOST="saeed.pythonanywhere.com")
        browser.get(self.url)
        token = browser.cookies["csrftoken"].value
        response = browser.post(
            self.url,
            {"name": "Anna", "email": "anna@example.com", "csrfmiddlewaretoken": token},
            HTTP_ORIGIN="https://saeed.pythonanywhere.com",
        )
        self.assertEqual(response.status_code, 403)  # why CSRF_TRUSTED_ORIGINS is set
