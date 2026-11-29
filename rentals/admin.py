from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import Group
from django.utils.html import format_html
from django.template.response import TemplateResponse
from django.utils import timezone

from . import booking, notifications, offices
from .models import Car, EmailLog, Office, Reservation


admin.site.site_header = "Rota"
admin.site.site_title = "Rota admin"
admin.site.index_title = "Owner dashboard"
admin.site.unregister(Group)  # Rota has one owner; groups would only add clutter

PILL_COLOURS = {
    "applied": "lime", "approved": "green", "rejected": "grey", "suspended": "red",
    "active": "green", "removed": "grey", "confirmed": "green", "cancelled": "grey",
    "sent": "green", "failed": "red", "replaced": "grey",
}


def status_pill(obj):
    """The status as a coloured word, easy to scan in a long list."""
    colour = PILL_COLOURS.get(obj.status, "grey")
    return format_html('<span class="rota-pill rota-pill-{}">{}</span>', colour, obj.get_status_display())


status_pill.short_description = "Status"
status_pill.admin_order_field = "status"


class OwnerActionsMixin:
    """Actions marked permissions=["owner"] are for the owner (a superuser) only (AD-6)."""

    def has_owner_permission(self, request):
        return request.user.is_superuser


@admin.register(Reservation)
class ReservationAdmin(OwnerActionsMixin, admin.ModelAdmin):
    """The owner's list of every booking across offices (R19), newest first.

    Read-only: adding or editing here would skip the booking rules (booking.py),
    and bookings are never deleted (AD-3). The owner cancels with an action that
    calls booking.cancel_reservation, which frees the dates and emails both sides (R22).
    """

    list_select_related = ["car__office"]
    list_display = [
        "created_at", "office_name", "car_name", "pickup_date", "return_date",
        "name", "email", "total_try", "total_usd", status_pill,
    ]
    date_hierarchy = "pickup_date"  # jump to a month or a day
    list_filter = ["status", "car__office"]
    search_fields = ["name", "email"]
    ordering = ["-created_at"]
    exclude = ["cancel_token"]  # the tourist's private link stays private
    actions = ["cancel_bookings"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # AD-3


    @admin.action(description="Cancel selected bookings (emails tourist and office)", permissions=["owner"])
    def cancel_bookings(self, request, queryset):
        # A booking already returned is history: cancelling it would only confuse the tourist.
        current = [r for r in queryset if r.return_date >= timezone.localdate()]
        cancelled = sum(booking.cancel_reservation(r, by=Reservation.CancelledBy.OWNER) for r in current)
        text = f"Cancelled {cancelled}."
        if skipped := len(current) - cancelled:
            text += f" Skipped {skipped} already cancelled."
        if past := len(queryset) - len(current):
            text += f" Skipped {past} already over."
        self.message_user(request, text, messages.SUCCESS if cancelled else messages.WARNING)


@admin.register(Office)
class OfficeAdmin(OwnerActionsMixin, admin.ModelAdmin):
    """The owner's list of offices with status and permit number (R5).

    Offices join through /office/apply/, so there is no Add button. Status and the
    office's user are read-only here: they change only through the actions, which
    call offices.py (AD-6, AD-14).
    """

    list_display = ["name", status_pill, "district", "permit_number", "email", "phone", "created_at"]
    list_filter = ["status", "district"]
    search_fields = ["name", "email", "permit_number"]
    readonly_fields = ["status", "user", "created_at"]
    actions = ["approve_offices", "reject_offices", "suspend_offices", "reinstate_offices",
               "send_password_links"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        # Deleting would orphan the office's login; the owner suspends instead.
        return False


    def get_readonly_fields(self, request, obj=None):
        # Once the office has a login, its email is that login: keep them equal (AD-5).
        if obj and obj.user_id:
            return [*self.readonly_fields, "email"]
        return self.readonly_fields

    def _run(self, request, queryset, change, done_word):
        done, skipped = 0, 0
        for office in queryset:
            try:
                if change(office):
                    done += 1
                else:
                    skipped += 1
            except offices.OfficeError as error:
                self.message_user(request, f"{office.name}: {error}", messages.ERROR)
        text = f"{done_word} {done}."
        if skipped:
            text += f" Skipped {skipped} (not in a state for this)."
        self.message_user(request, text, messages.SUCCESS if done else messages.WARNING)

    @admin.action(description="Approve selected offices (emails a set-password link)",
                  permissions=["owner"])
    def approve_offices(self, request, queryset):
        self._run(request, queryset, offices.approve, "Approved")

    @admin.action(description="Reject selected offices (emails them)", permissions=["owner"])
    def reject_offices(self, request, queryset):
        self._run(request, queryset, offices.reject, "Rejected")

    @admin.action(description="Suspend selected offices (emails them)", permissions=["owner"])
    def suspend_offices(self, request, queryset):
        self._run(request, queryset, offices.suspend, "Suspended")

    @admin.action(description="Reinstate selected offices (emails them)", permissions=["owner"])
    def reinstate_offices(self, request, queryset):
        self._run(request, queryset, offices.reinstate, "Reinstated")

    @admin.action(description="Email a new set-password link (approved offices)", permissions=["owner"])
    def send_password_links(self, request, queryset):
        self._run(request, queryset, offices.send_password_link, "Emailed a link to")


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    """Every email the site tried to send; filter by Failed and resend (AD-10)."""

    list_display = ["created_at", "to", "subject", status_pill, "error", "office"]
    list_filter = ["status"]
    search_fields = ["to", "subject"]
    actions = ["resend_emails"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # the log is the record of what was sent

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser  # emails hold personal data

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_resend_permission(self, request):
        return request.user.is_superuser  # sending email is the owner's call

    @admin.action(description="Resend selected failed emails", permissions=["resend"])
    def resend_emails(self, request, queryset):
        failed_logs = [log for log in queryset if log.status == EmailLog.Status.FAILED]
        results = [notifications.resend(log) for log in failed_logs]
        tried = [log for log in results if log is not None]
        sent = sum(log.status == EmailLog.Status.SENT for log in tried)
        text = f"Sent {sent}, failed {len(tried) - sent}."
        if not_tried := len(results) - len(tried):
            text += f" Not resent {not_tried} (office no longer approved, or an error; see the log)."
        if not_failed := len(queryset) - len(failed_logs):
            text += f" Skipped {not_failed} not failed."
        ok = sent == len(results)
        self.message_user(request, text, messages.SUCCESS if ok else messages.WARNING)


class RemoveReasonForm(forms.Form):
    reason = forms.CharField(label="Reason (sent to the office)",
                             max_length=Car._meta.get_field("removed_reason").max_length,
                             widget=forms.TextInput(attrs={"size": 60}))


@admin.register(Car)
class CarAdmin(OwnerActionsMixin, admin.ModelAdmin):
    """Every office's cars, read-only: offices manage their own cars. The owner can
    remove a listing with a reason (R20, AD-6); its bookings stay valid (AD-3)."""

    list_display = ["name", "office", status_pill, "daily_rate_try", "transmission", "seats",
                    "removed_by", "removed_reason"]
    list_filter = ["status", "office"]
    search_fields = ["name", "office__name"]
    actions = ["remove_listings"]


    @admin.action(description="Remove selected listings (asks for a reason, emails the office)",
                  permissions=["owner"])
    def remove_listings(self, request, queryset):
        """First shows a page asking for the reason, then removes the cars."""
        form = RemoveReasonForm(request.POST if "apply" in request.POST else None)
        if form.is_bound and form.is_valid():
            removed = sum(
                offices.remove_car(car, by=Car.RemovedBy.OWNER, reason=form.cleaned_data["reason"])
                for car in queryset.select_related("office")
            )
            text = f"Removed {removed}."
            if skipped := len(queryset) - removed:
                text += f" Skipped {skipped} already removed."
            self.message_user(request, text, messages.SUCCESS if removed else messages.WARNING)
            return None  # back to the list
        return TemplateResponse(request, "admin/rentals/car/remove_reason.html", {
            **self.admin_site.each_context(request),
            "title": "Remove listings",
            "cars": queryset.select_related("office"),
            "form": form,
            "action_checkbox_name": admin.helpers.ACTION_CHECKBOX_NAME,
            "opts": self.model._meta,
        })

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
