"""Story 11: settings are safe on the live site and unchanged on your PC.

Each check starts a fresh Python process with chosen environment variables,
so the settings this test run already loaded are never touched.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

PROJECT_DIR = Path(__file__).resolve().parents[2]

# Prints the settings we care about as JSON, or the error if Django refuses to start.
SHOW_SETTINGS = """
import json
try:
    import django
    from django.conf import settings
    django.setup()
    print(json.dumps({
        "debug": settings.DEBUG,
        "hosts": settings.ALLOWED_HOSTS,
        "uses_development_key": settings.SECRET_KEY == settings.DEVELOPMENT_SECRET_KEY,
        "secure_cookies": settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE,
        "static_root": str(settings.STATIC_ROOT),
        "trusted_origins": settings.CSRF_TRUSTED_ORIGINS,
    }))
except Exception as error:
    print(json.dumps({"error": type(error).__name__, "message": str(error)}))
"""

LIVE_KEY = "test-only-" + "x" * 50  # a stand-in for the real key, which lives only on PythonAnywhere


def load_settings(**env):
    """Settings as a fresh process sees them, with only these DJANGO_ variables set."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("DJANGO_")}
    clean["DJANGO_SETTINGS_MODULE"] = "carrental.settings"
    clean.update(env)
    result = subprocess.run(
        [sys.executable, "-c", SHOW_SETTINGS],
        cwd=PROJECT_DIR, env=clean, capture_output=True, text=True, timeout=60,
    )
    lines = result.stdout.strip().splitlines()
    if result.returncode != 0 or not lines:
        # Show the child process's real error instead of a confusing JSON error.
        raise AssertionError("Settings process failed:\n" + result.stderr)
    return json.loads(lines[-1])


class SettingsTests(SimpleTestCase):
    def test_on_your_pc_nothing_needs_setting(self):
        settings = load_settings()
        self.assertTrue(settings["debug"])
        # Any address with debug on, so a phone on the same Wi-Fi can open the PC's site.
        self.assertEqual(settings["hosts"], ["*"])
        self.assertTrue(settings["uses_development_key"])
        self.assertFalse(settings["secure_cookies"])
        self.assertEqual(settings["trusted_origins"], [])

    def test_live_values_come_from_the_environment(self):
        settings = load_settings(
            DJANGO_DEBUG="False",
            DJANGO_SECRET_KEY=LIVE_KEY,
            DJANGO_ALLOWED_HOSTS="saeed.pythonanywhere.com",
        )
        self.assertFalse(settings["debug"])
        self.assertEqual(settings["hosts"], ["saeed.pythonanywhere.com"])
        self.assertFalse(settings["uses_development_key"])
        self.assertTrue(settings["secure_cookies"])
        self.assertTrue(settings["static_root"].endswith("staticfiles"))
        # Forms posted from the live https address pass the CSRF check behind the proxy.
        self.assertEqual(settings["trusted_origins"], ["https://saeed.pythonanywhere.com"])

    def test_debug_off_with_the_development_key_refuses_to_start(self):
        settings = load_settings(DJANGO_DEBUG="False")
        self.assertEqual(settings["error"], "ImproperlyConfigured")
        self.assertIn("DJANGO_SECRET_KEY", settings["message"])

    def test_a_live_key_without_the_debug_line_still_means_debug_off(self):
        settings = load_settings(
            DJANGO_SECRET_KEY=LIVE_KEY,
            DJANGO_ALLOWED_HOSTS="saeed.pythonanywhere.com",
        )
        self.assertFalse(settings["debug"])

    def test_placeholder_short_or_empty_keys_refuse_to_start(self):
        for key in ("PASTE-THE-KEY-FROM-STEP-4-HERE", "short-key", ""):
            with self.subTest(key=key):
                settings = load_settings(DJANGO_DEBUG="False", DJANGO_SECRET_KEY=key)
                self.assertEqual(settings["error"], "ImproperlyConfigured")
