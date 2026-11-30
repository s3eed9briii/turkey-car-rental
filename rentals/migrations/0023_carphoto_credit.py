from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('rentals', '0022_friendly_names'),
    ]

    operations = [
        migrations.AddField(
            model_name='carphoto',
            name='credit',
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
