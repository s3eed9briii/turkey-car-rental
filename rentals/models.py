from django.db import models


class Car(models.Model):
    """One rental car with its price and the four short terms a tourist sees."""

    name = models.CharField(max_length=60)
    transmission = models.CharField(max_length=20)  # "Automatic" or "Manual"
    seats = models.PositiveSmallIntegerField()
    # Prices are set in Turkish lira; USD is calculated from it later (story 6).
    daily_rate_try = models.PositiveIntegerField()
    # The four terms (R7), one short line each.
    deposit_try = models.PositiveIntegerField()
    fuel_policy = models.CharField(max_length=60)
    mileage_limit = models.CharField(max_length=60)
    included = models.CharField(max_length=60)

    class Meta:
        ordering = ["id"]  # always list cars in the order they were added

    def __str__(self):
        return self.name

    def deposit_display(self):
        """Deposit with a thousands separator, e.g. "5,000 TRY"."""
        return f"{self.deposit_try:,} TRY"


class Reservation(models.Model):
    """One saved booking request. Totals are stored as shown at booking time (R9)."""

    # PROTECT: a car that has bookings can't be deleted by accident.
    car = models.ForeignKey(Car, on_delete=models.PROTECT, related_name="reservations")
    pickup_date = models.DateField()
    return_date = models.DateField()
    name = models.CharField(max_length=100)
    email = models.EmailField()
    # Whole numbers: lira and whole US dollars, fixed when the booking was made.
    total_try = models.PositiveIntegerField()
    total_usd = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pickup_date", "id"]

    def __str__(self):
        return f"{self.car.name}, {self.pickup_date} → {self.return_date}"
