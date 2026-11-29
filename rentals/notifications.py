"""Every email the site sends (architecture AD-10).

One function per email. Each one renders a text template from templates/emails/,
sends it through the default mailer and records an EmailLog row. A failed send is
recorded as "failed", never raised: the change that caused the email stands.
Services call these through queue(), so nothing is sent for a rolled-back change.
"""
from functools import partial

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import EmailLog


def queue(email_function, *args, **kwargs):
    """Send the email only after the current transaction commits."""
    transaction.on_commit(partial(email_function, *args, **kwargs))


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
    body = render_to_string(f"emails/{template}.txt", context)
    log = EmailLog(to=to, subject=subject, body=body, office=office)
    return _deliver(log)


def resend(log):
    """Send a logged email again, as it was (owner's admin action)."""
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
