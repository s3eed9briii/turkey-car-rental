"""Every car now has an office (AD-13, last step)."""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("rentals", "0011_delete_sample_cars")]
    operations = [
        migrations.AlterField(
            model_name="car",
            name="office",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name="cars", to="rentals.office"
            ),
        ),
    ]
