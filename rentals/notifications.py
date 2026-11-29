"""Every email the site sends (architecture AD-10).

One function per email. Each one renders a text template from templates/emails/,
sends it through the default mailer and records an EmailLog row. A failed send is
recorded as "failed", never raised: the change that caused the email stands.
Services call these through queue(), so nothing is sent for a rolled-back change.
"""
import logging
from functools import partial

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMessage
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import EmailLog

logger = logging.getLogger(__name__)

SUBJECT_MAX = EmailLog._meta.get_field("subject").max_length


def _never_raise(email_function, *args, **kwargs):
    """Run an email function after commit; any bug is logged, never shown as a 500."""
    try:
        email_function(*args, **kwargs)
    except Exception:
        logger.exception("Email %s could not be prepared or logged", email_function.__name__)


def queue(email_function, *args, **kwargs):
    """Send the email only after the current transaction commits."""
    transaction.on_commit(partial(_never_raise, email_function, *args, **kwargs))


def send_mail(subject, body, to, reply_to):
    """Send one plain-text email. The sender is a no-reply address, so replies go to reply_to."""
    EmailMessage(subject, body, to=to, reply_to=reply_to).send()


def absolute(path):
    """A full link for an email, e.g. https://example.com/office/login/."""
    return settings.SITE_URL + path


LINK_REMOVED = "[one-time link removed]"


def _reply_to(log):
    # Stored per email (tourist <-> office); otherwise the owner replies to the office
    # and everyone else replies to the owner.
    if log.reply_to:
        return [log.reply_to]
    if log.to == settings.OWNER_EMAIL and log.office is not None:
        return [log.office.email]
    return [settings.OWNER_EMAIL]


def _deliver(log, body=None):
    """Try to send one logged email (body: the real text, when the stored one hides a link)."""
    try:
        send_mail(log.subject, body if body is not None else log.body, [log.to], _reply_to(log))
    except Exception as error:  # SMTP down, bad login, timeout...: record, never raise
        log.status = EmailLog.Status.FAILED
        log.error = f"{type(error).__name__}: {error}"
    else:
        log.status = EmailLog.Status.SENT
        log.error = ""
        log.sent_at = timezone.now()
    log.save()
    return log


def _send(to, subject, template, context, *, office=None, reservation=None, reply_to="", secret=None):
    """Render, send and log one email. `secret` (a one-time link) is sent but never stored."""
    # One line (a newline in an office name would break the header), and it fits the column.
    subject = " ".join(subject.split())[:SUBJECT_MAX]
    body = render_to_string(f"emails/{template}.txt", context)
    if secret and secret not in body:
        logger.error("Email %s: one-time link not found in the body; not stored", template)
        stored = LINK_REMOVED
    else:
        stored = body.replace(secret, LINK_REMOVED) if secret else body
    log = EmailLog(to=to, subject=subject, kind=template, body=stored, office=office,
                   reservation=reservation, reply_to=reply_to)
    return _deliver(log, body)


def resend(log):
    """Send a failed email again (owner's admin action). Sent ones are left alone.

    An email with a one-time link is rebuilt with a fresh link, as a new log row,
    and the old row becomes "replaced"; only while the office is still approved
    (any other office could not use the link). Returns the row that was sent
    (or failed again), or None when nothing was tried.
    """
    if log.status != EmailLog.Status.FAILED:
        return None
    if log.kind in REBUILT_ON_RESEND:
        email_function, about_what = REBUILT_ON_RESEND[log.kind]
        about = getattr(log, about_what)
        if about is None or not _still_worth_sending(log.kind, about):
            return None  # stays failed
        try:
            new_log = email_function(about)
        except Exception:
            logger.exception("Could not rebuild email %s", log.pk)
            return None
        log.status = EmailLog.Status.REPLACED
        log.error = f"Resent as email #{new_log.pk} ({new_log.get_status_display().lower()})."
        log.save()
        return new_log
    return _deliver(log)

# ---- The emails ----

def set_password_link(user):
    """An absolute one-time link where an office user chooses a password (AD-5)."""
    path = reverse("office:set_password", kwargs={
        "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
        "token": default_token_generator.make_token(user),
    })
    return absolute(path)


def _to_office(office, subject, template, **context):
    return _send(office.email, subject, template, {"office": office, **context}, office=office)


def _to_office_with_link(office, subject, template):
    link = set_password_link(office.user)
    return _send(office.email, subject, template, {"office": office, "link": link},
                 office=office, secret=link)


def office_applied(office):
    """Tell the owner a new office applied (R1)."""
    admin_link = absolute(reverse("admin:rentals_office_change", args=[office.pk]))
    return _send(settings.OWNER_EMAIL, f"New office application: {office.name}", "office_applied",
                 {"office": office, "admin_link": admin_link}, office=office)


def office_approved(office):
    """Tell an approved office it can choose its password (R2)."""
    return _to_office_with_link(office, "Your office is approved", "office_approved")


def office_password_link(office):
    """A fresh set-password link the owner sends on request (R4)."""
    return _to_office_with_link(office, "Choose a new password", "office_password_link")


def office_rejected(office):
    """Tell an office its application was not approved (R2)."""
    return _to_office(office, "Your application to Istanbul Car Rental", "office_rejected")


def office_suspended(office):
    """Tell an office it is paused (R3)."""
    return _to_office(office, "Your office is paused", "office_suspended",
                      login_link=absolute(reverse("office:login")))


def office_reinstated(office):
    """Tell an office it is active again (R3)."""
    return _to_office(office, "Your office is active again", "office_reinstated",
                      login_link=absolute(reverse("office:login")))


def _day(day):
    """e.g. "Fri 4 Dec" (no leading zero, the same on every system)."""
    return f"{day:%a} {day.day} {day:%b}"


def booking_link(reservation):
    """The tourist's private booking page, where they can cancel (AD-9)."""
    return absolute(reverse("booking", args=[reservation.cancel_token]))


def booking_confirmed(reservation):
    """Tell the tourist their booking, where to collect the car and how to cancel (R12)."""
    link = booking_link(reservation)
    return _send(
        reservation.email,
        f"Your booking: {reservation.car_name}, {_day(reservation.pickup_date)}",
        "booking_confirmed",
        {"r": reservation, "link": link, "last_cancel_day": reservation.last_cancel_day},
        office=reservation.car.office, reservation=reservation,
        reply_to=reservation.car.office.email, secret=link,  # the office's current address
    )


def booking_received(reservation):
    """Tell the office about a new booking of one of its cars (R13)."""
    return _send(
        reservation.car.office.email,  # current address, even if it changed since booking
        f"New booking: {reservation.car_name}, {_day(reservation.pickup_date)} to {_day(reservation.return_date)}",
        "booking_received",
        {"r": reservation, "office_link": absolute(reverse("office:home"))},
        office=reservation.car.office, reservation=reservation, reply_to=reservation.email,
    )


def booking_cancelled_to_tourist(reservation):
    """Tell the tourist their booking is cancelled (R17, R22)."""
    return _send(
        reservation.email, f"Your booking is cancelled: {reservation.car_name}, {_day(reservation.pickup_date)}",
        "booking_cancelled_tourist", {"r": reservation},
        office=reservation.car.office, reservation=reservation,
        # The owner cancelled: questions go to the owner; otherwise to the office.
        reply_to=settings.OWNER_EMAIL if reservation.cancelled_by_owner else reservation.car.office.email,
    )


def booking_cancelled_to_office(reservation):
    """Tell the office a booking of its car is cancelled (R17, R22)."""
    return _send(
        reservation.car.office.email,
        f"Booking cancelled: {reservation.car_name}, {_day(reservation.pickup_date)} to {_day(reservation.return_date)}",
        "booking_cancelled_office", {"r": reservation},
        office=reservation.car.office, reservation=reservation,
        reply_to=settings.OWNER_EMAIL if reservation.cancelled_by_owner else reservation.email,
    )


def car_removed_by_owner(car):
    """Tell an office the owner took one of its cars off the site, and why (R20)."""
    return _to_office(car.office, f"Your car was removed: {car.name}", "car_removed",
                      car=car, cars_link=absolute(reverse("office:cars")))


# Emails rebuilt when resent: their private link was never stored, or their address
# may have changed. Each maps to (email function, what it is about).
REBUILT_ON_RESEND = {
    "office_approved": (office_approved, "office"),
    "office_password_link": (office_password_link, "office"),
    "booking_confirmed": (booking_confirmed, "reservation"),
    "booking_received": (booking_received, "reservation"),
    "booking_cancelled_office": (booking_cancelled_to_office, "reservation"),
}


def _still_worth_sending(kind, about):
    if kind in ("office_approved", "office_password_link"):
        return about.can_get_password_link  # any other office's link would be refused
    if kind == "booking_cancelled_office":
        return about.status == about.Status.CANCELLED
    return about.status == about.Status.CONFIRMED  # never "your car is booked" after a cancel
