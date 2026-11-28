from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse

from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """The owner's list of every booking (R11), behind the admin login.

    Read-only apart from delete: adding or editing here would skip the overlap
    rule (story 2), so bookings are only made through the site. Deleting a
    reservation cancels it and frees the car for those dates.
    """

    list_display = [
        "car",
        "pickup_date",
        "return_date",
        "name",
        "email",
        "total_try",
        "total_usd",
        "created_at",
    ]
    list_filter = ["car"]
    search_fields = ["name", "email"]
    ordering = ["-created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def response_delete(self, request, obj_display, obj_id):
        # Without change permission Django would go to the admin home page;
        # go back to the reservations list instead.
        response = super().response_delete(request, obj_display, obj_id)
        if isinstance(response, HttpResponseRedirect):
            return HttpResponseRedirect(reverse("admin:rentals_reservation_changelist"))
        return response
