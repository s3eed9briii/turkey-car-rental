"""`manage.py check --deploy` refuses placeholder email settings on the live site (AD-10, AD-12).

A deploy-only check, so the running v1 site keeps starting until these are set.
"""
from django.conf import settings
from django.core.checks import Error, Tags, register

PLACEHOLDERS = ("example.com", "localhost", "127.0.0.1")


@register(Tags.mail, deploy=True)
def email_settings_are_real(app_configs, **kwargs):
    if settings.DEBUG:
        return []
    errors = []
    for name in ("SITE_URL", "OWNER_EMAIL", "DEFAULT_FROM_EMAIL", "CONTACT_EMAIL"):
        value = getattr(settings, name, "")
        if not value or any(p in value for p in PLACEHOLDERS):
            errors.append(Error(
                f"{name} is still a placeholder ({value!r}).",
                hint=f"Set DJANGO_{name} on the live site.", id="rentals.E001",
            ))
    if getattr(settings, "SITE_OPERATOR", "") in ("", "the site owner"):
        errors.append(Error(
            "SITE_OPERATOR is not set: the privacy notice must name who runs the site.",
            hint="Set DJANGO_SITE_OPERATOR on the live site.", id="rentals.E003",
        ))
    options = getattr(settings, "MAILERS", {}).get("default", {}).get("OPTIONS", {})
    if not (options.get("username") and options.get("password")):
        errors.append(Error(
            "The email login is missing.",
            hint="Set DJANGO_EMAIL_HOST_USER and DJANGO_EMAIL_HOST_PASSWORD.", id="rentals.E002",
        ))
    return errors
