"""Delete the v1 sample cars (no office) and their reservations (AD-13).

The one exception to "reservations are never deleted" (AD-3): it runs before any
real booking exists. A new database then has no cars until offices add them.
"""
from django.db import migrations


def delete_cars_without_office(apps, schema_editor):
    Car = apps.get_model("rentals", "Car")
    Reservation = apps.get_model("rentals", "Reservation")
    orphans = Car.objects.filter(office__isnull=True)
    Reservation.objects.filter(car__in=orphans).delete()
    orphans.delete()


class Migration(migrations.Migration):
    dependencies = [("rentals", "0010_car_office_and_status")]
    operations = [migrations.RunPython(delete_cars_without_office, migrations.RunPython.noop)]
