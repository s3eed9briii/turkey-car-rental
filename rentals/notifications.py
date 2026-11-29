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
from django.core.mail import send_mail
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


def absolute(path):
    """A full link for an email, e.g. https://example.com/office/login/."""
    return settings.SITE_URL + path


def _deliver(log):
    """Try to send one logged email and record the result on the row."""
    try:
        send_mail(log.subject, log.body, None, [log.to])
    except Exception as error:  # SMTP down, bad login, timeout...: record, never raise
        log.status = EmailLog.Status.FAILED
        log.error = f"{type(error).__name__}: {error}"
    else:
        log.status = EmailLog.Status.SENT
        log.error = ""
        log.sent_at = timezone.now()
    log.save()
    return log


def _send(to, subject, template, context, *, office=None):
    # One line (a newline in an office name would break the header), and it fits the column.
    subject = " ".join(subject.split())[:SUBJECT_MAX]
    body = render_to_string(f"emails/{template}.txt", context)
    log = EmailLog(to=to, subject=subject, body=body, office=office)
    return _deliver(log)


def resend(log):
    """Send a failed email again, as it was (owner's admin action). Sent ones are left alone."""
    if log.status != EmailLog.Status.FAILED:
        return log
    return _deliver(log)

# ---- The emails ----

def office_applied(office):
    """Tell the owner a new office applied (R1)."""
    return _send(
        settings.OWNER_EMAIL,
        f"New office application: {office.name}",
        "office_applied",
        {
            "office": office,
            "admin_link": absolute(reverse("admin:rentals_office_change", args=[office.pk])),
        },
        office=office,
    )


def set_password_link(user):
    """An absolute one-time link where an office user chooses a password (AD-5)."""
    path = reverse("office:set_password", kwargs={
        "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
        "token": default_token_generator.make_token(user),
    })
    return absolute(path)


def office_approved(office):
    """Tell an approved office it can choose its password (R2)."""
    return _send(
        office.email,
        "Your office is approved",
        "office_approved",
        {"office": office, "link": set_password_link(office.user)},
        office=office,
    )


def office_rejected(office):
    """Tell an office its application was not approved (R2)."""
    return _send(
        office.email,
        "Your application to Istanbul Car Rental",
        "office_rejected",
        {"office": office},
        office=office,
    )
