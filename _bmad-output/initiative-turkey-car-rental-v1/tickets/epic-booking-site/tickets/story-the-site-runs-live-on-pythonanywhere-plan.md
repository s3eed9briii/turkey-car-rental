---
title: 'The site runs live on PythonAnywhere'
type: chore
ticket: '11'
created: '2026-11-28'
status: built
baseline_revision: 'f10e0293d713fa9b8265803e5810488e02a763bb'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The site only runs on Saeed's PC, with a secret key committed to git, debug pages on and no allowed hosts, so it cannot safely go on the internet, and the epic's goal (a friend books on the live site in under 2 minutes) cannot be checked.

**Approach:** Make the settings production-safe through environment variables (secret key, debug, allowed hosts), with local development unchanged; add what a server needs (a pinned `requirements.txt`, a `STATIC_ROOT` for collected static files); and write a step-by-step `DEPLOY.md` that Saeed follows to put the site on the PythonAnywhere free plan, create the live owner login, and keep it running.

## Boundaries & Constraints

**Always:** locally, `runserver` and the tests work exactly as now with no setup; on the server the secret key, debug flag and allowed host come from environment variables set in PythonAnywhere's WSGI file, never from git; the site refuses to start with debug off and the development key; debug defaults to on only when no production values are given; cookies are HTTPS-only when debug is off; `manage.py check --deploy` passes with production values (warnings that need a paid plan or custom domain are explained in `DEPLOY.md`); the guide is written for a beginner, one command or click per step; Saeed creates every account and password himself; the live database starts empty except for the 5 seeded cars.

**Decision (Saeed, 2026-11-28):** the code reaches PythonAnywhere through a **public GitHub repository** that Saeed creates and pushes to; the server runs `git clone` once and `git pull` for updates. Everything committed becomes public (app code and `_bmad-output/` planning documents); `db.sqlite3`, `.venv/`, `test_db.sqlite3` and `staticfiles/` stay ignored, and the BMad tool folders stay uncommitted.

**Never:** no new Python dependencies beyond Django; no change to app behaviour, templates or styles; no real tourist data or local test bookings copied to the server; the agent does not sign up, sign in, push to GitHub or deploy on Saeed's behalf.

</frozen-after-approval>

## Code Map

- `carrental/settings.py` lines 24–29 -- `SECRET_KEY`, `DEBUG = True`, `ALLOWED_HOSTS = []`: read `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` from `os.environ`; keep the current key only as the development fallback and raise `ImproperlyConfigured` if debug is off while it is still in use; `SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE = not DEBUG`. Line 131 -- add `STATIC_ROOT = BASE_DIR / "staticfiles"`.
- `requirements.txt` -- new: `Django==6.1.3` (the version in `.venv`).
- `.gitignore` -- add `staticfiles/`.
- `DEPLOY.md` -- new, project root. Sections: before you start (account, code on GitHub or uploaded, Python 3.13 image check); get the code onto PythonAnywhere (`git clone` in a Bash console); virtualenv and `pip install -r requirements.txt`; Web tab: manual config, Python 3.13, source and virtualenv paths; WSGI file with the three environment variables and a generated secret key; static mapping `/static/` → `.../staticfiles`; `migrate`, `collectstatic`, `createsuperuser`; Reload, Force HTTPS; the friend test; updating later (`git pull`, `migrate`, `collectstatic`, Reload); the monthly "extend" chore.
- `rentals/tests/test_settings.py` -- new: development defaults stay as now (debug on, local hosts); production values are read from the environment; debug off with the development key refuses to start. Uses a subprocess with a clean environment so the running test settings are untouched.

## Tasks & Acceptance

**Execution:**
- [ ] `carrental/settings.py` -- environment-driven secret, debug, hosts, secure cookies, `STATIC_ROOT` -- safe on the internet, unchanged locally
- [ ] `requirements.txt`, `.gitignore` -- what the server installs; collected files stay out of git
- [ ] `rentals/tests/test_settings.py` -- the three settings behaviours -- proves the guard
- [ ] `DEPLOY.md` -- the beginner's step-by-step -- Saeed can go live alone
- [ ] Saeed follows `DEPLOY.md` (human step); the friend test is the epic's `Done when`

**Acceptance Criteria:**
- Given no environment variables, when Saeed runs `runserver` or the tests, then everything works as before.
- Given `DJANGO_DEBUG=False` with a real secret key and the PythonAnywhere host, when `manage.py check --deploy` runs, then it reports no errors.
- Given debug off and the development key, when Django starts, then it refuses with a clear message.
- Given `DEPLOY.md`, when Saeed follows it on a new free account, then the site is live at `https://<username>.pythonanywhere.com/` and a friend can book a car there.

## Implementation Notes

- Implemented directly in the parent session. PythonAnywhere facts checked on the web (2026-11-28): accounts created after March 2025 are on the "innit" image with Python 3.11–3.13; free web apps live at `<username>.pythonanywhere.com`; static files are served by a Web-tab mapping.
- `check --deploy` with live values first failed on `mail.E001` (Django 6.1 refuses the console mail backend in production). The site sends no email, so the console backend is now set only when `DEBUG` is on.
- Found while writing the guide: behind PythonAnywhere's HTTPS proxy Django sees plain HTTP, so the browser's `Origin: https://…` would fail the CSRF check and every booking and admin login would get 403. `CSRF_TRUSTED_ORIGINS` is built from `ALLOWED_HOSTS` on the live site; two tests prove the 403 without it and the success with it.
- `check --deploy` with live values: no errors, two warnings (W004 HSTS, W008 SSL redirect), explained in `DEPLOY.md`.
- `collectstatic` copies 131 files to `staticfiles/`, which git ignores.
- Local site checked after the change: `/` returns 200 with the Search page. 78 tests pass.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 3 medium, 6 low, 0 false, 0 maybe-false. All patched; 78 tests pass.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| A missing `DJANGO_DEBUG` line with a live key left debug on | medium | patch | Debug defaults to on only when `DJANGO_SECRET_KEY` is absent; new test. |
| The guard accepted the `DEPLOY.md` placeholder, short or empty keys | medium | patch | Refuses keys under 50 chars, with fewer than 5 distinct characters, starting `django-insecure-`, or containing `PASTE`; new subtests. |
| BMad tool folders not in `.gitignore`; `git add .` would publish them | medium | patch | `.agents/`, `.claude/`, `_bmad/`, `skills-lock.json` added to `.gitignore`. |
| `ALLOWED_HOSTS` default dropped `[::1]` and `*.localhost` locally | low | patch | Default is empty again, so debug mode allows Django's local defaults. |
| Guide named an error page that never appears | low | patch | Now "Server Error (500)" / "Bad Request (400)", with the host hint. |
| Guide gave no way to run `check --deploy` with live values on the server | low | patch | Optional one-line check added in step 6. |
| No "commit first" step before pushing | low | patch | Step 1.0 checks `git status`. |
| Step 8 had two commands in one block | low | patch | Split. |
| Settings test hid the child process's real error | low | patch | Imports inside `try`; a failed or silent child raises with its stderr. |

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
- With `DJANGO_DEBUG=False`, a long random `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS=example.pythonanywhere.com`: `manage.py check --deploy` -- expected: no errors
- `.venv\Scripts\python manage.py collectstatic --noinput` with `STATIC_ROOT` -- expected: files copied to `staticfiles/`, which git ignores

**Manual checks (if no CLI):**
- Saeed follows `DEPLOY.md`; a friend books on the live site in under 2 minutes; Saeed sees it in the live admin.
