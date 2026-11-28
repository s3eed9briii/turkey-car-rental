"""The booking rule (R10) and the only place a reservation is saved (R9)."""
from django.db import transaction

from .models import Reservation
from .pricing import trip_total_try, try_to_usd


class BookingUnavailable(Exception):
    """The car already has a reservation that overlaps these dates."""


def overlapping(car, pickup_date, return_date):
    """Reservations of this car that overlap the dates.

    Two bookings overlap when each starts before the other's return date.
    So a booking may start on the day another one is returned (back-to-back).
    """
    return Reservation.objects.filter(
        car=car,
        pickup_date__lt=return_date,
        return_date__gt=pickup_date,
    )


def create_reservation(car, pickup_date, return_date, name, email):
    """Save a reservation, or raise BookingUnavailable if the dates are taken.

    The check and the save run in one transaction. Because SQLite is set to
    IMMEDIATE mode, the transaction takes the write lock first, so a second
    booking made at the same moment waits, then sees this one and is refused.
    """
    if return_date <= pickup_date:
        raise ValueError("The return date must be after the pickup date.")

    total_try = trip_total_try(car, pickup_date, return_date)
    with transaction.atomic():
        if overlapping(car, pickup_date, return_date).exists():
            raise BookingUnavailable("These dates aren't available")
        return Reservation.objects.create(
            car=car,
            pickup_date=pickup_date,
            return_date=return_date,
            name=name,
            email=email,
            total_try=total_try,
            total_usd=try_to_usd(total_try),
        )
