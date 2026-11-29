"""Fill the new booking columns for bookings made before them (AD-8, AD-9, AD-13).

Each booking gets its own cancel token, and the car, terms and office copied from
its car as they are now (the best we can do for old rows).
"""
import secrets

from django.db import migrations


def fill(apps, schema_editor):
    Reservation = apps.get_model("rentals", "Reservation")
    for r in Reservation.objects.select_related("car__office"):
        car, office = r.car, r.car.office
        r.cancel_token = secrets.token_urlsafe(32)
        r.car_name, r.transmission = car.name, car.transmission
        r.deposit_try, r.fuel_policy = car.deposit_try, car.fuel_policy
        r.mileage_limit, r.included = car.mileage_limit, car.included
        r.office_name, r.office_address = office.name, office.address
        r.office_phone, r.office_email = office.phone, office.email
        r.save()


class Migration(migrations.Migration):
    dependencies = [("rentals", "0016_reservation_snapshot")]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
