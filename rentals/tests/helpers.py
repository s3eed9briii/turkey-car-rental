"""Things several test files share: sample dates, URL and HTML helpers, a pinned "today"."""
from datetime import date, timedelta
from unittest import mock

from django.urls import reverse
from django.utils import timezone

# A weekend in December 2026 used across the tests.
FRI_4 = date(2026, 12, 4)
SAT_5 = date(2026, 12, 5)
SUN_6 = date(2026, 12, 6)
MON_7 = date(2026, 12, 7)
TUE_8 = date(2026, 12, 8)


def car_list_url(days_ahead=1, length=2):
    """The car list for valid future dates (it needs dates since story 4)."""
    pickup = timezone.localdate() + timedelta(days=days_ahead)
    return_date = pickup + timedelta(days=length)
    return f"{reverse('car_list')}?pickup_date={pickup}&return_date={return_date}"


def error_under(field, message):
    """The exact error paragraph the templates render under one field."""
    return f'<p class="field-error" id="id_{field}-error">{message}</p>'


class PinnedTodayMixin:
    """Makes "today" 1 Dec 2026 in Istanbul, so the December sample dates stay in the future."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1))
        patcher.start()
        self.addCleanup(patcher.stop)


class SampleCarsMixin:
    """An approved office with the five sample cars (rentals/samples.py), for each test.

    Since epic 2 a fresh database has no cars (AD-13); tests that need some use this.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        from rentals.samples import create_sample_office
        cls.sample_office = create_sample_office()


def book(car, pickup_date, return_date, name="Anna", email="anna@example.com"):
    """create_reservation with the total the booking page would have shown (AD-8)."""
    from rentals.booking import create_reservation
    from rentals.pricing import trip_total_try
    return create_reservation(car, pickup_date, return_date, name, email,
                              shown_total_try=trip_total_try(car, pickup_date, return_date))
