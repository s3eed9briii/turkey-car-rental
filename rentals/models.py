import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .districts import DISTRICTS

# An office's email becomes its login's username, which holds at most this many characters.
USERNAME_MAX = User._meta.get_field("username").max_length


class Office(models.Model):
    """A rental office that applied to sell on the site (R1).

    Only offices.py changes `status` (AD-14); the admin shows it read-only.
    """

    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    # Statuses whose user may log in (AD-4); a suspended office sees its pages read-only.
    CAN_LOG_IN = (Status.APPROVED, Status.SUSPENDED)

    name = models.CharField("business name", max_length=100)
    address = models.CharField(max_length=200)
    # Where tourists collect the car; tourists search by it.
    district = models.CharField(max_length=20, choices=DISTRICTS, blank=True)
    phone = models.CharField(max_length=30)
    # Always stored lower-cased (OfficeApplyForm); becomes the office user's login (AD-5).
    email = models.EmailField(unique=True)
    permit_number = models.CharField("rental permit number", max_length=50)
    status = models.CharField(max_length=10, choices=Status, default=Status.APPLIED)
    created_at = models.DateTimeField("applied on", auto_now_add=True)
    # The office's one login, created on approval (AD-5). PROTECT: deleting the user
    # by accident would lock the office out; the owner suspends instead.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="office",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def can_get_password_link(self):
        """Only an approved office with its user can use a set-password link (AD-5)."""
        return self.status == self.Status.APPROVED and self.user_id is not None

    def clean(self):
        if self.email and len(self.email) > USERNAME_MAX:
            raise ValidationError({"email": f"Please use an email of at most {USERNAME_MAX} characters"})

    def save(self, *args, **kwargs):
        # Lower-cased on every save (apply form and admin), so "unique" means any case.
        self.email = self.email.lower()
        super().save(*args, **kwargs)


class CarQuerySet(models.QuerySet):
    def listed(self):
        """The cars tourists may see and book: active, of an approved office (AD-7)."""
        return self.filter(status=Car.Status.ACTIVE, office__status=Office.Status.APPROVED)


class Car(models.Model):
    """One rental car of an office, with its price and the four short terms a tourist sees."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        REMOVED = "removed", "Removed"  # only offices.remove_car sets this (AD-14)

    class RemovedBy(models.TextChoices):
        OFFICE = "office", "Office"
        OWNER = "owner", "Owner"

    # PROTECT: an office with cars is suspended, never deleted.
    office = models.ForeignKey(Office, on_delete=models.PROTECT, related_name="cars")
    status = models.CharField(max_length=10, choices=Status, default=Status.ACTIVE)
    removed_by = models.CharField(max_length=10, choices=RemovedBy, blank=True)
    removed_reason = models.CharField(max_length=200, blank=True)
    removed_at = models.DateTimeField(null=True, blank=True)
    name = models.CharField(max_length=60)
    transmission = models.CharField(max_length=20)  # "Automatic" or "Manual"
    seats = models.PositiveSmallIntegerField()
    # Prices are set in Turkish lira; USD is worked out by pricing.py.
    daily_rate_try = models.PositiveIntegerField()
    # The four terms (R7), one short line each.
    deposit_try = models.PositiveIntegerField()
    fuel_policy = models.CharField(max_length=60)
    mileage_limit = models.CharField(max_length=60)
    included = models.CharField(max_length=60)

    objects = CarQuerySet.as_manager()

    class Meta:
        ordering = ["id"]  # always list cars in the order they were added

    def __str__(self):
        # With the office: two offices may both rent a "Toyota Corolla".
        return f"{self.name} ({self.office.name})"

    @property
    def can_change(self):
        """Its office may still change it: the car is active and the office approved (AD-4)."""
        return self.status == self.Status.ACTIVE and self.office.status == Office.Status.APPROVED

    @property
    def read_only_reason(self):
        """Why the office can't change this car, for the page; "" when it can."""
        if self.status != self.Status.ACTIVE:
            return "This car is removed. You can see its details but not change them."
        if self.office.status != Office.Status.APPROVED:
            return "Your office is paused, so cars can't be changed."
        return ""

    def deposit_display(self):
        """Deposit with a thousands separator, e.g. "5,000 TRY"."""
        return f"{self.deposit_try:,} TRY"


class CarPhoto(models.Model):
    """One photo of a car (AD-11); made only by photos.save_photo. Position 1 is shown first."""

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="cars/")
    position = models.PositiveSmallIntegerField()
    # Who took it, when the licence asks for a credit (the demo photos); empty for offices' own photos.
    credit = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.car.name}, photo {self.position}"


class Block(models.Model):
    """Days an office closed a car to bookings (R8), first and last day included.

    Made and removed only by booking.add_block / remove_block (AD-1).
    """

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="blocks")
    first_day = models.DateField()
    last_day = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["first_day", "id"]

    def __str__(self):
        return f"{self.car.name}: {self.first_day} to {self.last_day}"


def new_cancel_token():
    """A secret for the tourist's private cancel link (AD-9): 43 URL-safe characters."""
    return secrets.token_urlsafe(32)


class Reservation(models.Model):
    """One booking. It stores what the tourist saw (AD-8): totals, car, terms and office,
    so later edits by the office never change an existing booking."""

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"  # only booking.cancel_reservation sets this (AD-3)

    # PROTECT: a car that has bookings can't be deleted by accident.
    car = models.ForeignKey(Car, on_delete=models.PROTECT, related_name="reservations")
    class CancelledBy(models.TextChoices):
        TOURIST = "tourist", "Tourist"
        OWNER = "owner", "Owner"

    status = models.CharField(max_length=10, choices=Status, default=Status.CONFIRMED)
    cancelled_by = models.CharField(max_length=10, choices=CancelledBy, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_token = models.CharField(max_length=64, unique=True, default=new_cancel_token, editable=False)
    pickup_date = models.DateField()
    return_date = models.DateField()
    name = models.CharField(max_length=100)
    email = models.EmailField()
    # Whole numbers: lira and whole US dollars, fixed when the booking was made.
    total_try = models.PositiveIntegerField()
    total_usd = models.PositiveIntegerField()
    # Snapshot of the car and its terms at booking time.
    car_name = models.CharField(max_length=60, blank=True)
    transmission = models.CharField(max_length=20, blank=True)
    deposit_try = models.PositiveIntegerField(default=0)
    fuel_policy = models.CharField(max_length=60, blank=True)
    mileage_limit = models.CharField(max_length=60, blank=True)
    included = models.CharField(max_length=60, blank=True)
    # Snapshot of where to collect the car (R12, R14).
    office_name = models.CharField(max_length=100, blank=True)
    office_address = models.CharField(max_length=200, blank=True)
    office_phone = models.CharField(max_length=30, blank=True)
    office_email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pickup_date", "id"]
        verbose_name = "booking"

    def __str__(self):
        return f"{self.car_name or self.car.name}, {self.pickup_date} → {self.return_date}"

    def deposit_display(self):
        return f"{self.deposit_try:,} TRY"

    @property
    def cancelled_by_owner(self):
        return self.cancelled_by == self.CancelledBy.OWNER

    @property
    def tourist_can_cancel(self):
        """Confirmed, and today (Istanbul) is no later than the last cancel day (R15, R16)."""
        return self.status == self.Status.CONFIRMED and timezone.localdate() <= self.last_cancel_day

    @property
    def last_cancel_day(self):
        """The last day the tourist may cancel online: the day before pickup, Istanbul (AD-9)."""
        return self.pickup_date - timedelta(days=1)

    def copy_snapshot(self, car):
        """Copy the car, its terms and its office as the tourist sees them now (AD-8)."""
        office = car.office
        self.car_name, self.transmission = car.name, car.transmission
        self.deposit_try, self.fuel_policy = car.deposit_try, car.fuel_policy
        self.mileage_limit, self.included = car.mileage_limit, car.included
        self.office_name, self.office_address = office.name, office.address
        self.office_phone, self.office_email = office.phone, office.email


class EmailLog(models.Model):
    """One email the site tried to send (AD-10). The owner resends failed ones."""

    class Status(models.TextChoices):
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        REPLACED = "replaced", "Replaced by a new email"  # resent with a fresh link

    to = models.EmailField()
    subject = models.CharField(max_length=200)
    kind = models.CharField(max_length=40, blank=True)  # which email, e.g. "office_approved"
    # Kept so the owner can resend it; one-time links are removed before saving.
    body = models.TextField()
    status = models.CharField(max_length=10, choices=Status)
    error = models.TextField(blank=True)
    # What the email was about, for finding it in the admin.
    office = models.ForeignKey(
        Office, on_delete=models.SET_NULL, null=True, blank=True, related_name="emails"
    )
    reservation = models.ForeignKey(
        "Reservation", on_delete=models.SET_NULL, null=True, blank=True, related_name="emails"
    )
    reply_to = models.EmailField(blank=True)  # where replies go; empty = the owner
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "email"

    def __str__(self):
        return f"{self.subject} → {self.to}"
