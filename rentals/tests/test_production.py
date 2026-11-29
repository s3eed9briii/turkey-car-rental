"""Epic 5 story 2: production settings for PythonAnywhere EU (R24, AD-12).

Each check starts a fresh Python process with chosen environment variables.
"""
import json
import os
import subprocess
import sys

from django.test import SimpleTestCase

from .test_settings import LIVE_KEY, PROJECT_DIR

LIVE = {
    "DJANGO_SECRET_KEY": LIVE_KEY,
    "DJANGO_ALLOWED_HOSTS": "cars.example.org",
    "DJANGO_SITE_URL": "https://cars.example.org",
    "DJANGO_OWNER_EMAIL": "saeed@cars.example.org",
    "DJANGO_DEFAULT_FROM_EMAIL": "Istanbul Car Rental <hello@cars.example.org>",
    "DJANGO_CONTACT_EMAIL": "hello@cars.example.org",
    "DJANGO_SITE_OPERATOR": "Saeed (test)",
    "DJANGO_EMAIL_HOST_USER": "brevo-login",
    "DJANGO_EMAIL_HOST_PASSWORD": "test-only-not-a-real-password",
}
# example.org, not example.com: the deploy check treats example.com as a placeholder.

# Reads settings without django.setup(): the MySQL driver is installed only on the live site.
SHOW = """
import json
from django.conf import settings
db = settings.DATABASES["default"]
print(json.dumps({"engine": db["ENGINE"], "charset": db.get("OPTIONS", {}).get("charset"),
                  "ssl_redirect": getattr(settings, "SECURE_SSL_REDIRECT", False),
                  "hsts": getattr(settings, "SECURE_HSTS_SECONDS", 0),
                  "proxy": getattr(settings, "SECURE_PROXY_SSL_HEADER", None)}))
"""


def run(code_or_args, **env):
    clean = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
    clean["DJANGO_SETTINGS_MODULE"] = "carrental.settings"
    clean.update(env)
    args = [sys.executable, "-c", code_or_args] if isinstance(code_or_args, str) else [sys.executable, *code_or_args]
    return subprocess.run(args, cwd=PROJECT_DIR, env=clean, capture_output=True, text=True, timeout=120)


class ProductionSettingsTests(SimpleTestCase):
    def test_mysql_with_utf8mb4_when_the_db_variables_are_set(self):
        out = run(SHOW, **LIVE, DJANGO_DB_NAME="saeed$cars", DJANGO_DB_USER="saeed", DJANGO_DB_HOST="db.example.org")
        values = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual((values["engine"], values["charset"]), ("django.db.backends.mysql", "utf8mb4"))
        self.assertTrue(values["ssl_redirect"])
        self.assertEqual(values["hsts"], 2592000)
        self.assertEqual(values["proxy"], ["HTTP_X_FORWARDED_PROTO", "https"])

    def test_your_pc_keeps_sqlite_and_plain_http(self):
        values = json.loads(run(SHOW).stdout.strip().splitlines()[-1])
        self.assertEqual(values["engine"], "django.db.backends.sqlite3")
        self.assertFalse(values["ssl_redirect"])

    def test_deploy_check_passes_with_real_values(self):
        out = run(["manage.py", "check", "--deploy"], **LIVE)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        # Only the two optional HSTS warnings remain (subdomains, preload list).
        warnings = {line.split(")")[0].split("(")[-1] for line in (out.stdout + out.stderr).splitlines()
                    if line.startswith("?: (")}
        self.assertLessEqual(warnings, {"security.W005", "security.W021"})

    def test_deploy_check_fails_with_placeholders(self):
        out = run(["manage.py", "check", "--deploy"], DJANGO_SECRET_KEY=LIVE_KEY, DJANGO_ALLOWED_HOSTS="x.org")
        self.assertNotEqual(out.returncode, 0)
        for code in ("rentals.E001", "rentals.E002", "rentals.E003"):
            self.assertIn(code, out.stdout + out.stderr)
