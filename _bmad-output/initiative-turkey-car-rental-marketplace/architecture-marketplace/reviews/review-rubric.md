---
type: review
lens: rubric-walker
target: _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md
ticket: _bmad-output/initiative-turkey-car-rental-marketplace/initiative-turkey-car-rental-marketplace.md
brownfield: rentals/ (models, booking, pricing, views, admin, forms, urls, tests, migrations), carrental/settings.py, DEPLOY.md
date: '2026-11-29'
---

# Rubric review: Turkey Car Rental Marketplace architecture spine

## Verdict

**Revise before story planning.** The application-level decisions are strong. AD-1 to AD-9 name real divergence points (the single write path for availability, one overlap query, never deleting, office scoping, snapshots, token links), and most Rules are concrete enough to test. They also largely ratify v1: `booking.py`, `overlapping`, `create_reservation`, `BookingUnavailable`, `pricing.py`, the IMMEDIATE SQLite mode, `TIME_ZONE`, env-var config and session-only confirmation all carry over.

The **operational envelope** is the weak part. The spine does not cover moving from the live v1 site (free US account, SQLite) to a new EU account with MySQL. It does not name the production env vars, SMTP or domain settings. Its backup leaves photos out. Its central concurrency guarantee is never tested on the production database. Several cross-epic contracts are also left open: absolute URLs in emails, the removal reason, the office's view while suspended, and block date semantics. Different epics will fill each of these in differently. No finding is critical. Six are high.

Rubric scorecard:

| Check | Result |
| --- | --- |
| Fixes the real divergence points, misses none | Partly. Misses: site URL for email links, env-var names, block inclusive/exclusive at the form, car-removal race, set-password email path |
| Every Rule enforceable and prevents its divergence | Mostly. AD-1 is unverified on MySQL. AD-10 is contradicted by AD-5. AD-13 conflicts with AD-3 |
| Nothing Deferred lets two units diverge | Pass, with one exception: "Hosting inside Turkey" is an open legal gate, not a deferral |
| Named tech verified-current | Partly. MySQL driver and server version missing; Pillow 13.0.0 not checked against PyPI here |
| Ratifies, not contradicts, the codebase | Mostly. The `views.py` to `views/` split and the removal of admin delete are changes the spine does not call out as migrations of existing code |
| Covers every ticket requirement | Gaps: RULE-9 retention (OQ-8), RULE-11 deliverability, R20 reason, R3 "visible", R15/R16 conflict |
| Altitude dimensions decided, deferred or open | Fails on the operational envelope: v1 to EU cutover, environments, secrets, logging and alerting, off-site backup. There is no Open Questions section |

## Findings

### F1 [high]: No migration or cutover plan from the live v1 site to the new EU account

- **Location:** AD-12, AD-13; no section covers it.
- **Issue:** v1 runs on a free Beginner account on the US system (`<username>.pythonanywhere.com`, `db.sqlite3`, DEPLOY.md §2 and §7). PythonAnywhere EU (`eu.pythonanywhere.com`) is a separate account on a separate system. An account cannot be moved there, so this is a new account, a new username and a new web app. The spine never says:
  - whether any v1 data moves to MySQL, or production starts from an empty MySQL with only `migrate` run. AD-13 implies the second, but does not say so.
  - what happens to the old free site: shut it down, or point it at the new domain. Otherwise it keeps taking bookings that nobody sees.
  - the cutover order: EU account, MySQL database, env vars, `migrate`, superuser, media mapping, custom domain and certificate, DNS, then retiring v1.
  - that DEPLOY.md (free plan, SQLite, monthly extend, "Delete it if it was just a test") gets rewritten, or which epic does it ("ready for launch"?).

  Without this, epic 5 and the platform-baseline stories in epic 1 will each make it up.
- **Fix:** Add an AD such as "AD-14: Production starts empty on a new EU account". The Rule should say: no data is copied from v1. Production is created with `migrate` on an empty MySQL database. The v1 free web app is disabled (or shows a "moved to <domain>" page) once the domain is live. DEPLOY.md is replaced by an EU, MySQL and domain guide in the epic that first deploys to MySQL. List the cutover steps in order.

### F2 [high]: The double-booking guarantee (AD-1) is never tested on the database that runs it

- **Location:** AD-1, AD-12 ("development and tests use SQLite"), Conventions › Tests.
- **Issue:** On SQLite, `select_for_update()` does nothing. v1's protection is the IMMEDIATE transaction mode (settings.py lines 127-132), which the existing thread tests exercise. In production the protection is a MySQL InnoDB row lock that no test ever runs. AD-12 says it prevents "code that only works on one database", but its Rule only says dev and tests use SQLite, which is what allows that to happen. The Stack also leaves out the MySQL driver (`mysqlclient`, which Django 6.x needs at a minimum version), the MySQL server version (check it meets Django 6.1's minimum), `charset=utf8mb4` (Turkish names, `ş`/`ğ`, emoji in tourist names), and a `CONN_MAX_AGE` below PythonAnywhere's idle timeout. Without these, "MySQL server has gone away" errors are likely.
- **Fix:** Extend AD-12. Production `DATABASES` uses `mysqlclient` (pin it in `requirements.txt` and the Stack), `OPTIONS={'charset': 'utf8mb4'}`, and a short `CONN_MAX_AGE`, plus `TEST.NAME='<user>$test_carrental'`. Before launch, and before any change to `booking.py`, run the full test suite (including the concurrent-booking tests) once on PythonAnywhere against MySQL. Make that a done-when item in the epic that adopts MySQL. State in AD-1 that the lock on the car row is the first statement inside the atomic block, and that `create_reservation` re-reads `listed()` on the locked row.

### F3 [high]: The backup covers the database but not the photos; both sit on the same disk

- **Location:** AD-11, AD-12, R24 / RULE-10.
- **Issue:** AD-12 dumps MySQL into `~/backups/` on the same PythonAnywhere account. Photos (AD-11) live under `MEDIA_ROOT` on that disk and are not backed up at all. If the account is lost or a file is deleted by mistake, both are gone. The restore test only covers the database, so "one tested restore" does not prove the site can be rebuilt. The Rule also does not say how `mysqldump` gets its password (`~/.my.cnf`, not on the command line) or how files older than 14 days are removed.
- **Fix:** The daily task archives `media/` together with the dump, and at least weekly a copy goes off the account (for example, the owner downloads it, or it is pushed to a private storage bucket). The pre-launch restore test restores both the database and the photos into a scratch database and folder. Store the credentials in `~/.my.cnf` with mode 600.

### F4 [high]: Production config is not named, so the settings stories and the deploy stories will diverge

- **Location:** AD-12 ("Database settings come from environment variables"), AD-10, Conventions › Config, R24.
- **Issue:** settings.py today reads only `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS`, and its email block (lines 184-191) says the site sends no email. The marketplace needs new config: database host, name, user and password; Brevo SMTP host, port, login and key; `DEFAULT_FROM_EMAIL`; `MEDIA_ROOT`/`MEDIA_URL`; the custom domain in `ALLOWED_HOSTS` (and through it `CSRF_TRUSTED_ORIGINS`); and the base site URL (see F5). None of these has a name. Several stories, and DEPLOY.md, will each invent their own. RULE-11 ("pass the email service's spam checks") needs SPF, DKIM and DMARC on the sending domain in Brevo, which no AD or open question covers. The custom domain needs a paid-plan custom-domain web app and a Let's Encrypt certificate, also unmentioned. The spine also never says whether a staging environment exists. "Local plus production only" is a valid choice for a solo beginner, but it has to be written down.
- **Fix:** Add a table of the env vars to the spine (e.g. `DJANGO_DB_NAME`, `DJANGO_DB_USER`, `DJANGO_DB_PASSWORD`, `DJANGO_DB_HOST`, `DJANGO_EMAIL_HOST_USER`, `DJANGO_EMAIL_HOST_PASSWORD`, `DJANGO_DEFAULT_FROM_EMAIL`, `DJANGO_SITE_URL`). Keep the rule "if the DB vars are absent, SQLite" from AD-12. State "two environments: local (SQLite, console email) and production (MySQL, Brevo), no staging". Name the sending domain, and make Brevo domain authentication (SPF, DKIM, DMARC) a launch step.

### F5 [high]: Email links have no defined base URL, and AD-5 sends an email outside AD-10

- **Location:** AD-5, AD-9, AD-10.
- **Issue:** The cancel link (R12) and the set-password link (R2) must be absolute URLs. Emails are sent from `transaction.on_commit` inside services, where there is no `request`, and the admin action has a different request host than the tourist site. Each email function will build the domain its own way: from the request, from `django.contrib.sites`, or hard-coded. AD-5 also has the set-password link "built with Django's password-reset token views". The obvious way to do that is `PasswordResetForm.save()`, which calls `send_mail` itself, bypassing `notifications.py`, its templates, on-commit and failure logging. Mounting the stock password-reset URLs would also expose the public self-service reset that the ticket puts out of scope, unless the spine forbids it.
- **Fix:** In AD-10, require every absolute link to be built as `settings.SITE_URL + reverse(...)`. Add a `notifications.office_set_password(user)` that builds the link with `default_token_generator` and `urlsafe_base64_encode(user.pk)` and points it at a mounted `PasswordResetConfirmView` only. State that `/office/password_reset/` (the request form) is not mounted.

### F6 [high]: The car-removal and suspension paths are not under AD-1's lock, so a booking can land on a removed car

- **Location:** AD-1, AD-7, R6, R20, R3.
- **Issue:** R6 says an office can remove a car "with no future confirmed bookings". That check and the status change are not among the functions AD-1 locks (`create_reservation`, `cancel_reservation`, `add_block`, `remove_block`). If an office removes a car while a tourist books it, the remove can pass its "no future bookings" check, and the booking (whose car the view fetched before the removal) can also succeed. The result is a confirmed booking on a removed car, which the office cannot see as a live listing. `offices.remove_listing` and `offices.suspend_office` can race in the same way (less harmful, since bookings stay valid). The spine also does not say which module owns "office removes car". It is not listed in `offices.py`, which only covers owner actions.
- **Fix:** Add `booking.remove_car(car, by=OFFICE)` (or put it in `offices.py` with the same rule). It locks the car row with `select_for_update()`, checks for future confirmed reservations, and sets `status=removed`. `create_reservation` re-checks `Car.objects.listed()` on the locked row and raises `BookingUnavailable` if the car is no longer listed. Add this to AD-1's function list.

### F7 [medium]: The office's view while suspended contradicts R3

- **Location:** AD-4 (`@office_required` requires "office approved"), R3.
- **Issue:** R3 says a suspended office "cannot add cars" and "its confirmed bookings stay valid and visible". AD-4 locks a suspended office out of every `/office/` page, including its bookings list (R18). The office then cannot see bookings it still has to honour.
- **Fix:** Choose one and record it. (a) `@office_required` allows `approved` and `suspended`, and a second decorator, `@office_can_edit` (approved only), guards adding and editing cars, photos and blocks. Or (b) suspended means no login at all, and "visible" means visible to the owner. In that case raise it as an open question for the ticket.

### F8 [medium]: R20's "reason" has nowhere to live and no defined way to be entered

- **Location:** AD-6, Conventions › Statuses (Car `active/removed` with `removed_by`).
- **Issue:** R20 emails the office the reason a listing was removed. The Car model has `removed_by` but no reason field. A plain Django admin action cannot take free text without an intermediate form. One story may add a `removed_reason` field and another may pass the reason only to the email.
- **Fix:** Add `Car.removed_reason` (TextField, blank). `offices.remove_listing(car, reason)` sets status, `removed_by=OWNER` and the reason, then sends the email on commit. The admin action uses an intermediate confirmation form with a required reason. Apply the same pattern to `reject_office` and `suspend_office` if their emails carry a reason.

### F9 [medium]: The ticket contradicts itself on the cancellation cut-off, and the spine settles it silently

- **Location:** AD-9; ticket R15 vs R16 (PRD FR-15 vs FR-16, UJ-1).
- **Issue:** R15 says a tourist can cancel "until the end of the day before pickup". R16 and UJ-1 say the link refuses "from the day before pickup". AD-9 follows R16 (`today < pickup - 1`). That is a reasonable choice, but the spine presents it as settled even though it contradicts R15 word for word. Tests written from R15 will fail.
- **Fix:** In AD-9, state the rule as a date predicate, `timezone.localdate() < pickup_date - timedelta(days=1)`, with an example ("pickup on the 10th: cancel online until the end of the 8th"). Add an open question, or ask the PO, to fix R15's wording in the ticket.

### F10 [medium]: Data retention (RULE-9, OQ-8) conflicts with "never deleted" and is not raised

- **Location:** AD-3, AD-8; there is no Open Questions section.
- **Issue:** RULE-9 says tourist data is kept only as long as OQ-8 sets, then deleted. AD-3 says reservations are never deleted, and AD-8 copies more personal and contact data onto each reservation. A later retention job will either break AD-3 or never be built.
- **Fix:** Add an Open Questions section. Include OQ-8 with a provisional rule: when retention expires, a management command blanks `name` and `email` on finished reservations and keeps the row, so AD-3 still holds. Also list OQ-3 (language of office copy), OQ-11 (the lawyer on EU transfer, which currently appears as a deferral) and OQ-13 (the domain name). The ticket marks all of these as blocking.

### F11 [medium]: AD-13 deletes reservations, against AD-3, and misses a unique-field migration trap

- **Location:** AD-13, AD-3, AD-9.
- **Issue:** AD-13's data migration "deletes the cars with no office and their reservations". That is a one-off exception to AD-3 and should be labelled as one. `Reservation.car` is `on_delete=PROTECT` (models.py line 33), so the migration must delete reservations before cars. On MySQL, DDL is not transactional. If a single migration adds the field, deletes the data and then makes the field required, a failure halfway leaves the schema partly changed. Adding `cancel_token` (unique) to a table that still has rows gives every row the same callable default and fails the unique constraint.
- **Fix:** In AD-13, use three migrations in order: (1) add `Car.office` as nullable, plus the new Reservation fields with nullable `cancel_token`; (2) data migration that deletes reservations, then cars, where the car has no office (marked as the only exception to AD-3); (3) make `office` non-null and `cancel_token` unique and non-null. Take a backup before `migrate` in production.

### F12 [medium]: The `views/` package and the admin delete change are not stated as migrations of existing code

- **Location:** Structural Seed (`views/tourist.py`, `views/office.py`), AD-3; brownfield `rentals/views.py`, `rentals/urls.py`, `rentals/admin.py`, `rentals/tests/test_admin.py`.
- **Issue:** v1 has a single `rentals/views.py`, and `urls.py` does `from . import views` and calls `views.search` and the other views. The seed shows a package without saying which story moves the code, whether `views/__init__.py` re-exports the views, or whether `urls.py` changes. Two early stories could each start the split. v1's `ReservationAdmin` deliberately allows delete ("Deleting a reservation cancels it and frees the car"), and `test_admin.py::test_deleting_a_reservation_frees_the_car` asserts that. AD-3 reverses it, which is correct, but the spine does not tell the builder that the existing test must be replaced by a cancel-action test.
- **Fix:** Add a "Changes to v1 code" note. The first office story moves `views.py` to `views/tourist.py` unchanged, adds `views/__init__.py`, and updates `urls.py` to import from the package. It adds `rentals/office_urls.py` with `app_name='office'`. `ReservationAdmin` loses delete permission (`has_delete_permission` returns False, `delete_selected` removed). `test_deleting_a_reservation_frees_the_car` is replaced by a test of the cancel admin action that checks the dates are freed and the emails are sent.

### F13 [medium]: Block date semantics at the form and display are undefined

- **Location:** AD-2, Conventions › Dates.
- **Issue:** "Ranges are `[start, end)`" fits bookings (pickup and return days). An office blocking "5 to 7 December" means the 5th, 6th and 7th are blocked. If the block form stores the 7th as `end`, the 7th stays bookable. If it stores the 8th, the office list shows "5–8". The form, the list and `overlapping` will disagree.
- **Fix:** State it in AD-2. A block is stored half-open as `[first_day, last_day + 1)`. Office forms and lists show and accept the inclusive last day, and the conversion happens only in `booking.add_block` and one display helper. Also state the new return contract of `overlapping` (e.g. returns `bool`, or a `(reservations, blocks)` pair), because current callers use `.exists()` on a queryset.

### F14 [low]: Office login identity and email uniqueness are not fixed

- **Location:** AD-5.
- **Issue:** Office users log in "with email", but Django's `LoginView` authenticates on `username`. `User.email` is not unique, so a second application with the same email breaks one-user-per-office.
- **Fix:** Set `username` to the lowercased application email. `offices.apply` and `approve_office` reject an email already used by any office or user.

### F15 [low]: Photo rule details

- **Location:** AD-11.
- **Issue:** `upload_to="cars/<car id>/"` cannot be a plain string. It must be a callable, and the car must be saved before its photos. Phone photos need `ImageOps.exif_transpose` or they display rotated. Converting PNG or WebP with transparency to JPEG needs a conversion to RGB. The rule does not say whether files are deleted from disk when a photo is replaced.
- **Fix:** Use a callable `upload_to`, apply `exif_transpose` and convert to RGB before saving, and have `photos.delete_photo` remove the file.

### F16 [low]: Operations: logging and error alerts are not decided

- **Location:** AD-10 ("a sending failure is logged"); no Operations section.
- **Issue:** The spine does not say where logs go (PythonAnywhere's server and error logs) or how the owner learns of 500 errors or failed emails. As written, "logged" can mean anything.
- **Fix:** Use one `LOGGING` config that sends the `rentals` logger to stderr (which lands in PythonAnywhere's server log), and set `ADMINS` to the owner so 500 errors are emailed through Brevo. Or defer this explicitly with a reason.

### F17 [low]: Tech versions not checked here

- **Location:** Stack.
- **Issue:** Django 6.1.3 matches `requirements.txt` and the settings header. Python 3.13 matches DEPLOY.md's check. Pillow 13.0.0 and the 5 GB Developer-plan disk quota were not checked against PyPI or PythonAnywhere's pricing page in this review. The MySQL driver and its version are missing (see F2). Brevo's free tier has a daily send cap, which should be noted against RULE-11.
- **Fix:** Before epic 1, confirm each version on PyPI and PythonAnywhere. Add `mysqlclient` with its version, and record Brevo's daily limit next to the email AD.

## What is good and should stay

- AD-1, AD-2 and AD-8 extend v1's `booking.py` with the same names and the same half-open overlap rule, so the existing tests keep their meaning.
- AD-3 correctly reverses v1's "delete means cancel" admin behaviour, and says why.
- AD-4's rule ("no office view loads a Car, CarPhoto, Block or Reservation by id alone") can be checked in a single grep.
- AD-7 (one `listed()` queryset) and AD-9 (token links) close RULE-2 and RULE-12 cleanly.
- The Deferred items are safe. None of them lets two units build the same thing differently, apart from the OQ-11 point in F10.
