"""Office life cycle (architecture AD-14): every Office.status change happens here.

apply() saves a new application; approve, reject, suspend and reinstate follow.
"""
from django.db import transaction

from . import notifications


def apply(form):
    """Save a valid OfficeApplyForm as an "applied" office and tell the owner (R1)."""
    with transaction.atomic():
        office = form.save()
        notifications.queue(notifications.office_applied, office)
    return office
