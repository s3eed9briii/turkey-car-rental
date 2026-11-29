"""The booking rule (R10) and the only place a reservation is saved (R9)."""
from django.db import transaction
from django.utils import timezone

from .models import Car, Reservation
from .pricing import trip_total_try, try_to_usd


class BookingUnavailable(Exception):
    """The car is taken for these dates."""


class CarNotListed(BookingUnavailable):
    """The car was removed, or its office paused, after the page was opened."""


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

    The check and the save run in one transaction that first locks the car's row
    (AD-1: select_for_update on MySQL; on SQLite, IMMEDIATE mode takes the write
    lock), so a second booking made at the same moment waits, then sees this one
    and is refused. The car is re-read through Car.objects.listed() (AD-7), so a car
    removed or an office suspended a moment ago can't be booked.
    """
    if return_date <= pickup_date:
        raise ValueError("The return date must be after the pickup date.")

    with transaction.atomic():
        # of=("self",): lock only the car's row, not its office's (the query joins it).
        car = Car.objects.listed().select_for_update(of=("self",)).filter(pk=car.pk).first()
        if car is None:
            raise CarNotListed("This car is no longer available")
        total_try = trip_total_try(car, pickup_date, return_date)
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


def has_future_bookings(car):
    """True while the car has a booking that hasn't ended (return day today or later, Istanbul)."""
    return Reservation.objects.filter(car=car, return_date__gte=timezone.localdate()).exists()
