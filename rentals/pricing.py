"""The one place prices are calculated (R4, R5).

Prices are set in Turkish lira (TRY). US dollars are calculated from TRY with
the single rate setting `TRY_PER_USD` and shown as whole dollars.
"""
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings


def rental_days(pickup_date, return_date):
    """Days between pickup and return: Mon -> Thu is 3 days."""
    return (return_date - pickup_date).days


def trip_total_try(car, pickup_date, return_date):
    """The whole trip in lira: daily rate x rental days."""
    return car.daily_rate_try * rental_days(pickup_date, return_date)


def try_to_usd(amount_try):
    """Lira to whole US dollars, rounding .5 up. Reads the rate each time it's called."""
    dollars = Decimal(amount_try) / settings.TRY_PER_USD
    return int(dollars.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
