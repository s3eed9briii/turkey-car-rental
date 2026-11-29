"""The owner's dashboard at the top of /admin/: what needs doing, and today's numbers."""
from datetime import timedelta

from django import template
from django.urls import reverse
from django.utils import timezone

from rentals.models import Car, EmailLog, Office, Reservation

register = template.Library()


@register.inclusion_tag("admin/rentals_dashboard.html")
def owner_dashboard():
    today = timezone.localdate()
    week = today + timedelta(days=7)
    confirmed = Reservation.objects.filter(status=Reservation.Status.CONFIRMED)
    offices = reverse("admin:rentals_office_changelist")
    bookings = reverse("admin:rentals_reservation_changelist")
    return {
        "todo": [
            {
                "number": Office.objects.filter(created_at__date__gte=today - timedelta(days=7)).count(),
                "what": "new offices this week (check their permits)",
                "go": "See new offices",
                "url": f"{offices}?o=-5",
                "kind": "attention",
            },
            {
                "number": EmailLog.objects.filter(status=EmailLog.Status.FAILED).count(),
                "what": "emails that failed to send",
                "go": "Resend them",
                "url": f"{reverse('admin:rentals_emaillog_changelist')}?status__exact=failed",
                "kind": "problem",
            },
        ],
        "numbers": [
            {"number": confirmed.filter(pickup_date=today).count(), "what": "pickups today",
             "go": "See bookings", "url": f"{bookings}?status__exact=confirmed"},
            {"number": confirmed.filter(pickup_date__gt=today, pickup_date__lte=week).count(),
             "what": "pickups in the next 7 days", "go": "See bookings", "url": f"{bookings}?status__exact=confirmed"},
            {"number": Office.objects.filter(status=Office.Status.APPROVED).count(), "what": "offices selling",
             "go": "See offices", "url": f"{offices}?status__exact=approved"},
            {"number": Car.objects.listed().count(), "what": "cars tourists can book",
             "go": "See cars", "url": f"{reverse('admin:rentals_car_changelist')}?status__exact=active"},
        ],
    }
