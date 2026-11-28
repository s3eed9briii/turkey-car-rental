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
