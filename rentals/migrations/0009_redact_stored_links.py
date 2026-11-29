"""Remove one-time set-password links from email bodies stored before they were redacted."""
import re

from django.db import migrations

LINK = re.compile(r"https?://\S*/office/set-password/\S+")


def redact(apps, schema_editor):
    EmailLog = apps.get_model("rentals", "EmailLog")
    for log in EmailLog.objects.filter(body__contains="/office/set-password/"):
        log.body = LINK.sub("[one-time link removed]", log.body)
        log.kind = log.kind or "office_approved"
        log.save(update_fields=["body", "kind"])


class Migration(migrations.Migration):
    dependencies = [("rentals", "0008_emaillog_replaced")]
    operations = [migrations.RunPython(redact, migrations.RunPython.noop)]
