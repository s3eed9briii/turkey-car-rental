"""Sample office and cars, for tests and for a local demo database (manage.py seed_demo).

Never used by the live site: real cars come from real offices.
"""
from .models import Car, Office

# name, transmission, seats, daily rate (TRY), deposit (TRY), fuel, mileage, included
SAMPLE_CARS = [
    ("Toyota Corolla", "Automatic", 5, 1450, 5000, "Full-to-full", "Unlimited", "Basic insurance"),
    ("Renault Clio", "Manual", 5, 1250, 4000, "Full-to-full", "Unlimited", "Basic insurance"),
    ("Hyundai i20", "Automatic", 5, 1350, 4000, "Full-to-full", "300 km per day", "Basic insurance"),
    ("Fiat Egea", "Manual", 5, 1150, 3500, "Full-to-full", "300 km per day", "Basic insurance"),
    ("Dacia Duster", "Manual", 5, 1750, 6000, "Full-to-full", "Unlimited", "Basic insurance"),
]


def create_sample_office(name="Bosphorus Rent", email="bosphorus@example.com",
                         permit_number="TR-34-0001", status=Office.Status.APPROVED, cars=SAMPLE_CARS,
                         district="beyoglu"):
    """An office (approved by default, no login) with the five sample cars."""
    office = Office.objects.create(
        name=name, address="Istiklal Cd. 1, Beyoglu, Istanbul", phone="+90 212 555 0101",
        email=email, permit_number=permit_number, status=status, district=district,
    )
    for car_name, transmission, seats, rate, deposit, fuel, mileage, included in cars:
        Car.objects.create(
            office=office, name=car_name, transmission=transmission, seats=seats,
            daily_rate_try=rate, deposit_try=deposit, fuel_policy=fuel,
            mileage_limit=mileage, included=included,
        )
    return office
