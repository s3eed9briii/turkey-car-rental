from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.urls import reverse

from . import notifications, offices
from .models import Car, EmailLog, Office, Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """The owner's list of every booking (R11), behind the admin login.

    Read-only apart from delete: adding or editing here would skip the overlap
    rule (booking.py), so bookings are only made through the site. Deleting is
    replaced by a "Cancel booking" action in epic 4 (AD-3: bookings are never deleted).
    """

    list_select_related = ["car__office"]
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
    list_filter = ["car__office"]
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


@admin.register(Office)
class OfficeAdmin(admin.ModelAdmin):
    """The owner's list of offices with status and permit number (R5).

    Offices join through /office/apply/, so there is no Add button. Status and the
    office's user are read-only here: they change only through the actions, which
    call offices.py (AD-6, AD-14).
    """

    list_display = ["name", "status", "permit_number", "email", "phone", "created_at"]
    list_filter = ["status"]
    search_fields = ["name", "email", "permit_number"]
    readonly_fields = ["status", "user", "created_at"]
    actions = ["approve_offices", "reject_offices", "suspend_offices", "reinstate_offices",
               "send_password_links"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        # Deleting would orphan the office's login; the owner suspends instead.
        return False

    def has_owner_permission(self, request):
        return request.user.is_superuser  # approving creates a login: the owner's call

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

    list_display = ["created_at", "to", "subject", "status", "error", "office"]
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


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    """Every office's cars, read-only: offices manage their own cars; the owner's
    "remove listing" action arrives with epic 4 (AD-6)."""

    list_display = ["name", "office", "status", "daily_rate_try", "transmission", "seats"]
    list_filter = ["status", "office"]
    search_fields = ["name", "office__name"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
