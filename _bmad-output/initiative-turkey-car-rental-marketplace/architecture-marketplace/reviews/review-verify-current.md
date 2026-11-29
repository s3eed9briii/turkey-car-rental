---
review: verify-current
target: architecture-marketplace.md
date: 2026-11-29
verdict: needs-fixes
---

# Verify-current review: architecture spine

Checks the spine's Stack and committed decisions against the web and the installed environment (`.venv`: Python 3.13.17, Django 6.1.3, asgiref 3.13.0, sqlparse 0.6.1, tzdata 2026.6; `requirements.txt` holds only `Django==6.1.3`).

**Verdict: needs fixes.** The versions named are real and current. The blocker is a compatibility gap between Django 6.1's minimum MySQL version and what PythonAnywhere's EU system is confirmed to run. The Stack is also missing two packages the design needs.

## Findings

| # | Severity | What | Evidence | Fix |
| --- | --- | --- | --- | --- |
| F1 | **Critical** | Django 6.1 dropped support for MySQL < 8.4. PythonAnywhere staff said on 2026-10-26 that MySQL 8.4 is "available in the US", with migration on request by email to support. Nothing found confirms 8.4 on the **EU** system, and existing databases there may still run 8.0, which is past end of life. If so, AD-12 (EU plus included MySQL) breaks with Django 6.1.3. The spine and memlog only say "MySQL included" and never check the version. | https://docs.djangoproject.com/en/6.1/releases/6.1/ (section "Dropped support for MySQL < 8.4"); https://docs.djangoproject.com/en/6.1/ref/databases/ ; https://www.pythonanywhere.com/forums/topic/36691/ ; https://eu.pythonanywhere.com/forums/topic/137/ | In AD-12, require MySQL ≥ 8.4 and add a launch-gate step: run `SELECT VERSION();` on the EU account, and if it is below 8.4, email support@pythonanywhere.com to move to 8.4 before the first migrate. Record the version in the Stack (`MySQL 8.4.x`, not "provider-managed"). Fallbacks if EU has no 8.4: the PythonAnywhere Postgres add-on (Postgres ≥ 15, price unconfirmed) or the US system (but that interacts with KVKK question OQ-11). |
| F2 | **High** | A MySQL driver is missing from the Stack and from `requirements.txt`. Django needs **mysqlclient ≥ 2.2.1** (latest 2.3.2, Python ≥ 3.10, classifiers up to 3.14). PythonAnywhere's docs say that inside a virtualenv you must install it yourself (`pip install mysqlclient`). Building it on Windows for local development is not confirmed: no cp313 Windows wheel was verified. | https://docs.djangoproject.com/en/6.1/ref/databases/#mysql-db-api-drivers ; https://pypi.org/project/mysqlclient/ ; https://help.pythonanywhere.com/pages/UsingMySQL/ | Add `mysqlclient 2.3.2` (production only) to the Stack. Keep it out of the local install, for example in a `requirements-prod.txt` or with a note in DEPLOY.md, because development uses SQLite. Add `pip install mysqlclient` to the deploy steps. |
| F3 | **High** | Pillow is not installed and not in `requirements.txt`. AD-11 and `ImageField` need it. The version is fine: PyPI's latest is **13.0.0**, `requires_python >=3.11`, with classifiers for 3.11 to 3.15, so Python 3.13 is supported. | https://pypi.org/project/Pillow/ | Add `Pillow==13.0.0` to `requirements.txt` in the first story that adds `CarPhoto`. The Stack entry is correct. |
| F4 | **Medium** | `select_for_update()` behaviour. On MySQL it locks only when the filter uses an indexed or unique field; otherwise it takes a full-table write lock. On SQLite it "will have no effect", so tests on SQLite never exercise AD-1's lock. Django runs MySQL at `read committed` by default. AD-1 is correct (lock by the car's pk, keep IMMEDIATE on SQLite), but no test proves the MySQL path. | https://docs.djangoproject.com/en/6.1/ref/databases/ (MySQL "Row locking with QuerySet.select_for_update()"; SQLite notes) | In AD-1, state: lock with `Car.objects.select_for_update().get(pk=car.pk)`; do not override `isolation_level`. Add one manual or scripted check against MySQL before launch: run the test suite once with MySQL settings on PythonAnywhere. |
| F5 | **Medium** | Django 6.1 adds a `MAILERS` setting and **deprecates the `EMAIL_*` settings**, plus the `fail_silently`, `connection`, `auth_user` and `auth_password` arguments of `send_mail()`. AD-10 says "send_mail over SMTP" and "a sending failure is logged". If that is built with `fail_silently=True` or `EMAIL_HOST*` settings, it raises deprecation warnings now and breaks in the next major release. | https://docs.djangoproject.com/en/6.1/releases/6.1/ (Email section, deprecations) | In AD-10 or Config: configure SMTP through `MAILERS["default"]` (`django.core.mail.backends.smtp.EmailBackend`, OPTIONS host, port, username, password, use_tls from env). Catch exceptions in `notifications.py` with `try/except` plus `logger.exception` instead of `fail_silently`. |
| F6 | **Low** | Set-password link (AD-5). `PasswordResetConfirmView` (`<uidb64>/<token>/`, `reset_url_token='set-password'`) is current in 6.1. However, `PasswordResetView`/`PasswordResetForm` **does not email users with an unusable password**, and AD-5 creates the user that way. The approval email must build the link itself with `default_token_generator.make_token(user)` and `urlsafe_base64_encode(force_bytes(user.pk))`. Calling the reset form would silently send nothing. The link expires after `PASSWORD_RESET_TIMEOUT`; the 3-day default was not confirmed on the fetched page. | https://docs.djangoproject.com/en/6.1/topics/auth/default/#django.contrib.auth.views.PasswordResetView ; https://docs.djangoproject.com/en/6.1/ref/settings/#password-reset-timeout | In AD-5, say explicitly that `offices.approve_office` generates the uid and token and `notifications` sends the link to `PasswordResetConfirmView` at `/office/set-password/<uidb64>/<token>/`. Note the expiry, and note that the office's later "forgot password" flow works only after the first password is set. |
| F7 | **Low** | Brevo free tier: Brevo's own pages confirm **300 emails/day** with SMTP relay on the free plan. The help article with the SMTP host and port returned 403, so `smtp-relay.brevo.com:587` and the free-plan branding rules are **unconfirmed**. The memlog still says "vendor pages to confirm". | https://www.brevo.com/free-smtp-server/ ; https://www.brevo.com/features/email-api/ | Stack: `Brevo SMTP relay, free tier (300/day)`. Put the host, port and SMTP key in env vars and confirm them in the Brevo dashboard during setup, together with domain SPF/DKIM. |
| F8 | **Low** | PythonAnywhere Developer plan: confirmed at $10/month, or €10/month on the EU system since Jan 2026. It includes 1 web app, 3 workers, 5 GB disk, MySQL, 20 scheduled tasks (covers AD-12's daily dump) and custom domains. The cached EU pricing page is stale and still shows the old plans. The Postgres add-on price is unconfirmed. | https://blog.pythonanywhere.com/222/ ; https://www.pythonanywhere.com/pricing/ | No change needed. Optionally add "€10/month" to the Stack row. |
| F9 | **Info** | Confirmed: Django 6.1.3 exists (security release, about 2026-11-03), and the 6.1 series supports Python 3.12 to 3.15, so the pinned Python 3.13 is fine. The SQLite minimum is now 3.37.0; Python 3.13's bundled SQLite exceeds it. The MySQL time-zone tables (`mysql_tzinfo_to_sql`) matter only for date-truncation queries with `USE_TZ`. The spine uses `DateField`, so this is low risk. | https://docs.djangoproject.com/en/6.1/releases/6.1/ ; https://www.djangoproject.com/weblog/2026/aug/05/django-61-released/ | None. |

## Suggested Stack table

| Name | Version |
| --- | --- |
| Python | 3.13 |
| Django | 6.1.3 |
| Pillow | 13.0.0 |
| mysqlclient (production only) | 2.3.2 (Django needs ≥ 2.2.1) |
| MySQL (PythonAnywhere EU, production) | 8.4.x required by Django 6.1 — confirm on the account |
| SQLite (development, tests) | bundled with Python (≥ 3.37 required) |
| PythonAnywhere | Developer plan, EU system, €10/month |
| Brevo | SMTP relay, free tier 300/day |
