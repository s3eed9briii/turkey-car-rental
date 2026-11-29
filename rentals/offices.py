"""Office and car life cycle (architecture AD-14): every Office.status and Car.status
change happens here, plus the office's car edits and the owner's set-password links.

Office: applied -> approved | rejected, approved <-> suspended. Car: active -> removed.
Each change locks the row, re-reads the status and does nothing (returns False) when
the change no longer applies, so a double click or two owners at once never send a
second email or make a second user.
"""
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from django.utils import timezone

from . import booking, notifications
from .models import Car, Office

Status = Office.Status


class OfficeError(Exception):
    """A change the owner asked for that can't be made; the message says why."""


def sign_up(form):
    """Create an office from a valid OfficeApplyForm, ready to sell at once, with its
    login (username = email, AD-5), and tell the owner (R1). Returns the office."""
    User = get_user_model()
    with transaction.atomic():
        office = form.save(commit=False)
        user = User(username=office.email.lower(), email=office.email.lower())
        user.set_password(form.cleaned_data["password1"])
        user.save()
        office.user = user
        office.status = Status.APPROVED
        office.save()
        notifications.queue(notifications.office_joined, office)
    return office


def _locked(office):
    return Office.objects.select_for_update().get(pk=office.pk)


def approve(office):
    """Approve an applied office: create its user and email a set-password link (R2)."""
    User = get_user_model()
    with transaction.atomic():
        office = _locked(office)
        if office.status != Status.APPLIED:
            return False
        if User.objects.filter(username__iexact=office.email).exists():
            # Never hand an existing account (maybe the owner's) to an office.
            raise OfficeError(f"A user named {office.email} already exists.")
        user = User(username=office.email, email=office.email)
        user.set_unusable_password()  # the office chooses it from the emailed link
        try:
            with transaction.atomic():
                user.save()
        except IntegrityError:  # someone made that user a moment ago
            raise OfficeError(f"A user named {office.email} already exists.") from None
        office.user = user
        office.status = Status.APPROVED
        office.save(update_fields=["user", "status"])
        notifications.queue(notifications.office_approved, office)
    return True


def reject(office):
    """Reject an applied office and tell it; no user is made (R2)."""
    with transaction.atomic():
        office = _locked(office)
        if office.status != Status.APPLIED:
            return False
        office.status = Status.REJECTED
        office.save(update_fields=["status"])
        notifications.queue(notifications.office_rejected, office)
    return True


def _move(office, from_status, to_status, email_function):
    with transaction.atomic():
        office = _locked(office)
        if office.status != from_status:
            return False
        office.status = to_status
        office.save(update_fields=["status"])
        notifications.queue(email_function, office)
    return True


def suspend(office):
    """Pause an approved office: it keeps its login and bookings, read-only (R3)."""
    return _move(office, Status.APPROVED, Status.SUSPENDED, notifications.office_suspended)


def reinstate(office):
    """Make a suspended office active again, with the same user (R3)."""
    return _move(office, Status.SUSPENDED, Status.APPROVED, notifications.office_reinstated)


def send_password_link(office):
    """Email an approved office a fresh set-password link (R4: the owner resets passwords)."""
    office.refresh_from_db()
    if not office.can_get_password_link:
        return False
    notifications.queue(notifications.office_password_link, office)
    return True


HAS_FUTURE_BOOKINGS = "This car has future bookings. Contact us to remove it."


def remove_car(car, by, reason=""):
    """Take a car off the site for good (R6, AD-14): active -> removed.

    Under the car's row lock (AD-1), so no booking can slip in meanwhile. An office
    can't remove a car with future bookings; the owner can, and those bookings stay
    valid (AD-3). Returns False if the car was already removed.
    """
    if by not in Car.RemovedBy.values:
        raise ValueError(f"Unknown remover {by!r}")
    with transaction.atomic():
        car = Car.objects.select_for_update().get(pk=car.pk)
        if car.status != Car.Status.ACTIVE:
            return False
        # Only the owner may remove a car with future bookings (they stay valid, AD-3).
        if by != Car.RemovedBy.OWNER and booking.has_future_bookings(car):
            raise OfficeError(HAS_FUTURE_BOOKINGS)
        car.status = Car.Status.REMOVED
        car.removed_by = by
        car.removed_reason = reason
        car.removed_at = timezone.now()
        car.save(update_fields=["status", "removed_by", "removed_reason", "removed_at"])
        if by == Car.RemovedBy.OWNER:
            notifications.queue(notifications.car_removed_by_owner, car)  # with the reason (R20)
    return True


def save_car_edit(car, form):
    """Save an office's valid CarForm for an existing car, under the car lock (AD-1).

    Re-checks that the car can still change, and writes only the form's fields, so an
    edit can never bring back a car removed while the form was open.
    """
    fields = list(form.Meta.fields)
    with transaction.atomic():
        car = Car.objects.select_for_update(of=("self",)).select_related("office").get(pk=car.pk)
        if not car.can_change:
            raise OfficeError(car.read_only_reason)
        for field in fields:
            setattr(car, field, form.cleaned_data[field])
        car.save(update_fields=fields)
    return car
