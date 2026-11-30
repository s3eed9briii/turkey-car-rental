"""The booking rule (R10) and the only place a reservation is saved (R9)."""
from datetime import timedelta

from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from . import notifications
from .models import Block, Car, Reservation
from .pricing import trip_total_try, try_to_usd


class BookingUnavailable(Exception):
    """The car is taken for these dates."""


class PriceChanged(Exception):
    """The total differs from the one the tourist was shown (AD-8)."""


class CarNotListed(BookingUnavailable):
    """The car was removed, or its office paused, after the page was opened."""


def _booking_overlaps(pickup_date, return_date):
    """Bookings that overlap the stay (AD-2, half-open): each starts before the other ends.

    So a booking may start on the day another one is returned (back-to-back).
    """
    return Q(pickup_date__lt=return_date, return_date__gt=pickup_date)


def _block_overlaps(pickup_date, return_date):
    """Blocks that touch the stay: a block covers [first_day, last_day + 1 day), so the
    car can be returned on a block's first day or picked up the day after its last."""
    return Q(first_day__lt=return_date, last_day__gte=pickup_date)


CONFIRMED = Q(status=Reservation.Status.CONFIRMED)  # a cancelled booking frees its dates (R15)


def overlapping(car, pickup_date, return_date):
    """Confirmed reservations of this car that overlap the dates."""
    return Reservation.objects.filter(CONFIRMED, _booking_overlaps(pickup_date, return_date), car=car)


def overlapping_blocks(car, pickup_date, return_date):
    """Blocks of this car that touch the dates."""
    return Block.objects.filter(_block_overlaps(pickup_date, return_date), car=car)


def taken_periods(car, pickup_date, return_date):
    """Why the car isn't free for these dates, in date order: ("booked", pickup, return) for
    each booking and ("closed", first_day, last_day) for each block the office set."""
    periods = [("booked", r.pickup_date, r.return_date) for r in overlapping(car, pickup_date, return_date)]
    periods += [("closed", b.first_day, b.last_day) for b in overlapping_blocks(car, pickup_date, return_date)]
    return sorted(periods, key=lambda p: p[1])


def free_from(car, day):
    """The first day from `day` on when the car can be picked up (not booked, not closed),
    or None when it's taken for the whole next year."""
    from datetime import timedelta
    horizon = day + timedelta(days=366)
    taken = sorted(
        [(r.pickup_date, r.return_date) for r in overlapping(car, day, horizon)]
        + [(b.first_day, b.last_day + timedelta(days=1)) for b in overlapping_blocks(car, day, horizon)]
    )
    start = day
    moved = True
    while moved:  # back-to-back bookings and blocks: keep moving past whatever covers `start`
        moved = False
        for first, end in taken:  # each covers [first, end): the car is out on those days
            if first <= start < end:
                start, moved = end, True
    return start if start < horizon else None


def add_today_status(cars, today=None):
    """Mark each car with today's status: car.free_today, and car.free_from when it's out now."""
    from django.utils import timezone
    today = today or timezone.localdate()
    for car in cars:
        car.free_from = free_from(car, today)
        car.free_today = car.free_from == today
    return cars


def is_available(car, pickup_date, return_date):
    """No booking and no block overlaps these dates: the one check pages and bookings use."""
    return not (overlapping(car, pickup_date, return_date).exists()
                or overlapping_blocks(car, pickup_date, return_date).exists())


def with_availability(cars, pickup_date, return_date):
    """The same check for a whole list of cars in one query (the car list page).

    Each car gets `booked` and `blocked`; it is available when both are False.
    """
    return cars.annotate(
        booked=Exists(Reservation.objects.filter(
            CONFIRMED, _booking_overlaps(pickup_date, return_date), car=OuterRef("pk"))),
        blocked=Exists(Block.objects.filter(_block_overlaps(pickup_date, return_date), car=OuterRef("pk"))),
    )


def create_reservation(car, pickup_date, return_date, name, email, shown_total_try):
    """Save a reservation, or raise BookingUnavailable if the dates are taken, or
    PriceChanged if the total isn't the `shown_total_try` the tourist saw (AD-8).

    The booking copies the totals, the car, its terms and the office (AD-8) and gets
    a secret cancel token (AD-9).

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
        car = (Car.objects.listed().select_for_update(of=("self",)).select_related("office")
               .filter(pk=car.pk).first())
        if car is None:
            raise CarNotListed("This car is no longer available")
        # Dates first: a taken car can't be booked at any price.
        if not is_available(car, pickup_date, return_date):
            raise BookingUnavailable("These dates aren't available")
        total_try = trip_total_try(car, pickup_date, return_date)
        if total_try != shown_total_try:
            raise PriceChanged("The price changed; please check it again.")
        reservation = Reservation(
            car=car,
            pickup_date=pickup_date,
            return_date=return_date,
            name=name,
            email=email,
            total_try=total_try,
            total_usd=try_to_usd(total_try),
        )
        reservation.copy_snapshot(car)
        reservation.save()
        # After commit, so a booking that fails to save sends nothing (AD-10).
        notifications.queue(notifications.booking_confirmed, reservation)
        notifications.queue(notifications.booking_received, reservation)
        return reservation


def has_future_bookings(car):
    """True while the car has a booking returned after today (Istanbul), as AD-1 defines it.

    A booking returned today counts as done: the car can be removed that day.
    """
    return Reservation.objects.filter(CONFIRMED, car=car, return_date__gt=timezone.localdate()).exists()


BLOCK_HAS_BOOKING = "These dates have a booking."


def add_block(car, first_day, last_day):
    """Close a car for these days (first and last included), under the car lock (AD-1).

    Refused with BookingUnavailable(BLOCK_HAS_BOOKING) if a booking overlaps them.
    """
    if last_day < first_day:
        raise ValueError("The last day must not be before the first day.")
    with transaction.atomic():
        car = Car.objects.select_for_update(of=("self",)).select_related("office").get(pk=car.pk)
        if not car.can_change:  # removed, or its office paused, meanwhile
            raise BookingUnavailable(car.read_only_reason)
        if overlapping(car, first_day, last_day + timedelta(days=1)).exists():
            raise BookingUnavailable(BLOCK_HAS_BOOKING)
        return Block.objects.create(car=car, first_day=first_day, last_day=last_day)


def remove_block(block):
    """Open the days again."""
    with transaction.atomic():
        car = Car.objects.select_for_update(of=("self",)).select_related("office").get(pk=block.car_id)
        if not car.can_change:
            raise BookingUnavailable(car.read_only_reason)
        block.delete()


def last_cancel_day(reservation):
    """The one cut-off (AD-9): the day before pickup, Istanbul (Reservation.last_cancel_day)."""
    return reservation.last_cancel_day


class TooLateToCancel(Exception):
    """From the pickup day on, the tourist must call the office (R16)."""


def cancel_reservation(reservation, by):
    """Cancel a confirmed booking, free its dates and tell both sides (AD-3, R15-R17, R22).

    Under the car's row lock; re-reads the booking and returns False without any
    effect if it is already cancelled, so a double click sends no second email. A
    tourist can't cancel from the pickup day on (TooLateToCancel); the owner can.
    """
    if by not in Reservation.CancelledBy.values:
        raise ValueError(f"Unknown canceller {by!r}")
    with transaction.atomic():
        Car.objects.select_for_update().get(pk=reservation.car_id)
        reservation = Reservation.objects.get(pk=reservation.pk)
        if reservation.status != Reservation.Status.CONFIRMED:
            return False
        if by == Reservation.CancelledBy.TOURIST and not reservation.tourist_can_cancel:
            raise TooLateToCancel
        reservation.status = Reservation.Status.CANCELLED
        reservation.cancelled_by = by
        reservation.cancelled_at = timezone.now()
        reservation.save(update_fields=["status", "cancelled_by", "cancelled_at"])
        notifications.queue(notifications.booking_cancelled_to_tourist, reservation)
        notifications.queue(notifications.booking_cancelled_to_office, reservation)
    return True
