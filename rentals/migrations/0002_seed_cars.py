"""Load the 5 sample cars, so every fresh database gets them from `migrate`."""
from django.db import migrations

# Sample data (the PRD leaves it to the builder). Prices are in TRY.
SAMPLE_CARS = [
    # name, transmission, seats, daily rate, deposit, fuel, mileage, included
    ("Toyota Corolla", "Automatic", 5, 1450, 5000, "Full-to-full", "Unlimited", "Basic insurance"),
    ("Renault Clio", "Manual", 5, 1250, 4000, "Full-to-full", "Unlimited", "Basic insurance"),
    ("Hyundai i20", "Automatic", 5, 1350, 4000, "Full-to-full", "300 km per day", "Basic insurance"),
    ("Fiat Egea", "Manual", 5, 1150, 3500, "Full-to-full", "300 km per day", "Basic insurance"),
    ("Dacia Duster", "Manual", 5, 1750, 6000, "Full-to-full", "Unlimited", "Basic insurance"),
]


def add_cars(apps, schema_editor):
    # Use the historical model, as Django recommends inside migrations.
    Car = apps.get_model("rentals", "Car")
    for name, transmission, seats, rate, deposit, fuel, mileage, included in SAMPLE_CARS:
        Car.objects.create(
            name=name,
            transmission=transmission,
            seats=seats,
            daily_rate_try=rate,
            deposit_try=deposit,
            fuel_policy=fuel,
            mileage_limit=mileage,
            included=included,
        )


def remove_cars(apps, schema_editor):
    Car = apps.get_model("rentals", "Car")
    Car.objects.filter(name__in=[car[0] for car in SAMPLE_CARS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("rentals", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_cars, remove_cars),
    ]
