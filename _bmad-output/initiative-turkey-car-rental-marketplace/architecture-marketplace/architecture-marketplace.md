---
name: 'Turkey Car Rental Marketplace'
type: architecture-spine
purpose: build-substrate
altitude: initiative
paradigm: 'Django layered monolith (MVT with a service layer)'
scope: 'Owner, office and tourist sides of the marketplace on the existing Django app, its data, email, photos, database, hosting and cutover'
status: final
created: '2026-11-29'
updated: '2026-11-29'
binds: [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23, R24]
sources:
  - _bmad-output/initiative-turkey-car-rental-marketplace/initiative-turkey-car-rental-marketplace.md
  - DEPLOY.md
---

# Architecture Spine — Turkey Car Rental Marketplace

## Design Paradigm

One Django project (`carrental`), one app (`rentals`), server-rendered, layered: **views → services → models**. Views read and render; every state change in AD-1, AD-3 and AD-14 goes through a service. Tourists at `/`, offices at `/office/`, the owner in Django admin at `/admin/`. The existing single `views.py` becomes a package (`views/tourist.py`, `views/office.py`) in epic 1's first story.

```mermaid
flowchart TD
  TV[views/tourist.py] --> S
  OV[views/office.py] --> S
  ADM[admin.py owner] --> S
  subgraph S[services]
    B[booking.py]
    P[pricing.py]
    O[offices.py]
    N[notifications.py]
    PH[photos.py]
  end
  B --> P
  B --> N
  O --> B
  O --> N
  S --> M[models.py]
  TV --> M
  OV --> M
  ADM --> M
```

Views and admin may read models; only services write the entities in AD-1, AD-3 and AD-14. Services never import views.

## Invariants & Rules

### AD-1 — Only `booking.py` changes availability, under the car lock [ADOPTED, extended]

- **Binds:** R6, R8, R11, R15, R16, R20, R22; RULE-1, RULE-13
- **Prevents:** a page creating, cancelling or blocking dates without the overlap check, or a booking landing on a car that is being removed.
- **Rule:** reservations and blocks change only through `booking.py` (`create_reservation`, `cancel_reservation`, `add_block`, `remove_block`). Each runs in `transaction.atomic()`, locks the car row with `select_for_update()` first, then re-reads what it checks: `create_reservation` re-checks the car is in `Car.objects.listed()` and refuses a block or overlap; `add_block` refuses overlap with a confirmed reservation. On SQLite the `IMMEDIATE` transaction mode stays.

### AD-2 — One overlap definition, half-open ranges

- **Binds:** R8, R9, R11; RULE-1
- **Prevents:** the car list, booking form and block form disagreeing on "taken" or on the last day.
- **Rule:** `booking.overlapping(car, start, end)` is the only overlap query: confirmed reservations and blocks, ignoring cancelled ones, as `[start, end)`. Reservations store pickup and return as given (back-to-back allowed). Block forms ask for the first and last blocked day and store `end = last + 1 day`; pages show `end − 1 day`. `booking.has_future_bookings(car)` (confirmed, `return_date > today`) is the only "future booking" test.

### AD-3 — Reservations are never deleted; status changes are idempotent

- **Binds:** R3, R6, R15–R17, R20, R22; RULE-13
- **Prevents:** a booking vanishing, double emails, or two cancellers overwriting each other.
- **Rule:** a reservation ends only by `cancel_reservation(reservation, by=TOURIST|OWNER)`: under the AD-1 lock it re-reads the reservation, returns without effect if already cancelled, else sets `status=cancelled`, `cancelled_by`, `cancelled_at` and queues both emails once. Admin delete is off for reservations (replacing v1's delete and its test). Personal data retention (prd OQ-8) will anonymize fields, never delete rows.

### AD-4 — Office pages are scoped to the logged-in office

- **Binds:** R4–R8, R18; RULE-3, RULE-12
- **Prevents:** one office reaching another's data by changing an id in the URL.
- **Rule:** every `/office/` page except apply and login uses `@office_required`, which sets `request.office` and fetches only through it, e.g. `get_object_or_404(Car, pk=pk, office=request.office)`. An approved office has full access; a suspended office can log in and see its bookings read-only (R3, R18) but cannot change cars, photos or blocks; a rejected or applied office cannot log in. Cars with `status=removed` are read-only to the office.

### AD-5 — Roles and identity map onto Django auth

- **Binds:** R1, R2, R4, R19–R22
- **Prevents:** a second login system, logins that never match, or a second user for one office.
- **Rule:** the owner is a Django superuser and works only in `/admin/`; the owner's email for notices is `settings.OWNER_EMAIL`. An office user is a non-staff `User` with `username` = `email` = the office's application email, lower-cased and unique; `Office.user` is one-to-one; the application email changes only by the owner. Tourists have no account. Approval creates the user with an unusable password; reinstating a suspended office reuses it. The set-password link is built with `default_token_generator` and sent by `notifications.py`; only Django's `PasswordResetConfirmView` is routed (at `/office/set-password/<uidb64>/<token>/`), never the self-service request view. The owner can resend the link from the admin. Login uses `LoginView` at `/office/login/`. Passwords use Django's default hashers.

### AD-6 — Owner actions are admin actions over services

- **Binds:** R2, R3, R20, R22
- **Prevents:** admin edits that change a status without the emails and side effects.
- **Rule:** approve, reject, suspend, reinstate, remove listing (with a reason typed on an intermediate admin page), cancel booking and resend set-password link are admin actions calling the services in AD-14 and AD-3. Status fields are read-only in admin forms.

### AD-7 — One "listed" queryset decides what tourists see

- **Binds:** R3, R9, R10, R20; RULE-2, RULE-7
- **Prevents:** a removed car or a suspended office's car appearing.
- **Rule:** tourist pages and `create_reservation` use only `Car.objects.listed()` (car `active`, office `approved`). Every listing shows the office's name and permit number.

### AD-8 — A booking snapshots what the tourist saw

- **Binds:** R6, R11–R14, R18; RULE-5
- **Prevents:** a later office edit changing an existing booking, or a tourist booked at a price never shown.
- **Rule:** the booking form posts the TRY total it showed; `create_reservation` refuses if the current total differs ("The price changed; please check it again"). It copies onto the reservation: totals in TRY and USD, car name, deposit, fuel policy, mileage limit, what's included, and the office's name, address, phone and email. Emails, confirmation and both booking lists read the snapshot.

### AD-9 — Tourist links use a secret token; one cut-off function

- **Binds:** R12, R15, R16; RULE-6, RULE-12
- **Prevents:** guessing a booking from a number, or the email and the cancel page disagreeing on the last day.
- **Rule:** each reservation has a unique `cancel_token = secrets.token_urlsafe(32)`; the cancel page is `/booking/<token>/`. `booking.last_cancel_day(reservation)` = pickup date − 1 day (Istanbul); the check and every message use it: cancel allowed through that day, refused from the pickup day.

### AD-10 — Emails: one module, after commit, recorded

- **Binds:** R1, R2, R12, R13, R17, R20, R22; RULE-11, RULE-13
- **Prevents:** each feature sending its own mail, mail for a rolled-back booking, or a lost email nobody sees.
- **Rule:** every email is a function in `notifications.py` with templates in `templates/emails/`, sent through Django 6.1's `MAILERS` (Brevo SMTP in production, console in development). Services queue them with `transaction.on_commit`. Each send writes an `EmailLog` row (to, subject, related reservation or office, status `sent/failed`, error); failures never undo the change. The owner sees failed emails in the admin and can resend them. Links in emails are absolute, built from `settings.SITE_URL`.

### AD-11 — Photos are files on disk, resized on upload

- **Binds:** R5, R6, R10
- **Prevents:** inconsistent sizes, huge uploads, or files saved before their car exists.
- **Rule:** `CarPhoto(car, image, position)`, 1–5 per car, added only to a saved car from its edit page. `photos.save_photo` accepts JPEG, PNG or WebP up to 5 MB, resizes to at most 1600 px wide with Pillow, saves JPEG at `cars/<car id>/<random>.jpg` under `MEDIA_ROOT`. `/media/` is served by a PythonAnywhere static mapping in production and by Django in development only.

### AD-12 — Production: PythonAnywhere EU, MySQL 8.4, backups [ADOPTED]

- **Binds:** R24; RULE-9, RULE-10, RULE-11
- **Prevents:** code that works on one database only, an unsupported MySQL, or a restore missing photos.
- **Rule:** production is a new PythonAnywhere Developer account on the EU system with MySQL 8.4 (Django 6.1's minimum; check `SELECT VERSION()` first and ask support to upgrade if lower), `utf8mb4`, driver `mysqlclient` installed only there; development and tests use SQLite. Settings come from environment variables: `DJANGO_DB_NAME`, `DJANGO_DB_USER`, `DJANGO_DB_PASSWORD`, `DJANGO_DB_HOST` (SQLite when absent), `DJANGO_EMAIL_HOST_USER`, `DJANGO_EMAIL_HOST_PASSWORD`, `DJANGO_DEFAULT_FROM_EMAIL`, `DJANGO_SITE_URL`, `DJANGO_OWNER_EMAIL`, plus the three from `DEPLOY.md`. A daily scheduled task writes a `mysqldump` and a `media/` archive to `~/backups/`, keeping 14 days; the owner downloads the latest to his PC weekly. Before launch: the full test suite passes once against the production MySQL, a restore of both is tested, and the domain's SPF, DKIM and DMARC records for Brevo pass.

### AD-13 — Migration and cutover from v1

- **Binds:** R24; MVP scope
- **Prevents:** sample cars next to real ones, a failing unique column on old rows, or two live sites.
- **Rule:** the first marketplace migration adds `Office` and a nullable `Car.office`, then a data migration deletes the cars with no office and their reservations (the one exception to AD-3, before any real booking exists); `Car.office` then becomes required. New unique columns on existing rows are added nullable, filled, then made unique. Production on the EU account starts from migrations alone; no v1 data is copied. At cutover the domain points to the EU account, the v1 free site is disabled, and `DEPLOY.md` is rewritten (epic 5).

### AD-14 — Statuses have one owner and fixed transitions

- **Binds:** R1–R3, R6, R20, R21
- **Prevents:** two paths giving a car or office a status the other doesn't expect.
- **Rule:** `offices.py` owns `Office.status` and `Car.status`; each change runs under a row lock, re-reads the current status and emails only on a real change. Office: `applied → approved | rejected`, `approved ↔ suspended`. Car: `active → removed` only, by `offices.remove_car(car, by=OFFICE|OWNER, reason)`, which takes the AD-1 car lock and, for `OFFICE`, refuses when `has_future_bookings(car)`; owner removal keeps future bookings valid (AD-3).

```mermaid
flowchart LR
  subgraph Tourist
    T[/ search, cars, reserve, confirmation, /booking/token/]
  end
  subgraph Office
    OF[/office/ apply, login, cars, photos, blocks, bookings]
  end
  subgraph Owner
    AdminSite[/admin/]
  end
  T --> Svc[services]
  OF --> Svc
  AdminSite --> Svc
  Svc --> DB[(MySQL 8.4 prod / SQLite dev)]
  Svc --> Mail[Brevo SMTP]
  Svc --> Media[(media/ on disk)]
  DB --> Bk[(~/backups daily)]
  Media --> Bk
```

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Naming | Singular models (`Office`, `Car`, `CarPhoto`, `Block`, `Reservation`, `EmailLog`); services are verbs; office URL names in the `office:` namespace. |
| Statuses | `TextChoices`: Office `applied/approved/rejected/suspended`; Car `active/removed`, `removed_by` `office/owner`, `removed_reason`; Reservation `confirmed/cancelled`, `cancelled_by` `tourist/owner`. |
| Dates | `DateField`, half-open `[start, end)`; "today" is `timezone.localdate()` (Istanbul). |
| Money | Whole TRY integers; USD only via `pricing.py`; reservations store both. |
| Errors | Services raise `BookingUnavailable`, `PermissionDenied` or `ValueError` with user-facing copy; views render it. |
| Templates | `templates/rentals/`, `templates/office/`, `templates/emails/`; pages extend `rentals/base.html` and use `site.css`. |
| Config | Secrets and host values from environment variables (AD-12). |
| Tests | One module per area under `rentals/tests/` with `helpers.py`; services tested directly; locking checked once on MySQL (AD-12). |

## Stack

| Name | Version |
| --- | --- |
| Python | 3.13 |
| Django | 6.1.3 |
| Pillow | 13.0.0 |
| mysqlclient (production only) | 2.3.2 |
| MySQL (PythonAnywhere EU, production) | 8.4 |
| SQLite (development, tests) | bundled with Python 3.13 |
| PythonAnywhere | Developer plan, EU system |
| Brevo | SMTP relay, free tier |

## Structural Seed

```mermaid
erDiagram
  OFFICE ||--o| USER : "office user"
  OFFICE ||--o{ CAR : lists
  CAR ||--o{ CAR_PHOTO : has
  CAR ||--o{ BLOCK : "blocked for"
  CAR ||--o{ RESERVATION : "booked as"
  RESERVATION ||--o{ EMAIL_LOG : "emails"
  OFFICE ||--o{ EMAIL_LOG : "emails"
```

```text
rentals/
  models.py          # Office, Car, CarPhoto, Block, Reservation, EmailLog
  booking.py         # AD-1, AD-2, AD-3, AD-8, AD-9
  pricing.py         # unchanged from v1
  offices.py         # AD-5, AD-14
  photos.py          # AD-11
  notifications.py   # AD-10
  views/tourist.py   # /
  views/office.py    # /office/
  admin.py           # owner, AD-6
  templates/rentals/ templates/office/ templates/emails/
  tests/
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| R1–R3, R21 onboarding, suspension, office list | `offices.py`, `views/office.py`, `admin.py` | AD-5, AD-6, AD-10, AD-14 |
| R4 office login | Django auth, `views/office.py` | AD-4, AD-5 |
| R5–R7 cars, photos, permit on listing | `views/office.py`, `photos.py`, `offices.py` | AD-4, AD-7, AD-11, AD-14 |
| R8 blocked dates | `booking.py`, `views/office.py` | AD-1, AD-2, AD-4 |
| R9–R14 search, booking, emails, confirmation | `views/tourist.py`, `booking.py`, `notifications.py` | AD-1, AD-2, AD-7, AD-8, AD-10 |
| R15–R17 tourist cancellation | `views/tourist.py`, `booking.py` | AD-3, AD-9, AD-10 |
| R18 office bookings | `views/office.py` | AD-4, AD-8 |
| R19, R20, R22 owner bookings, removal, cancel | `admin.py`, `offices.py`, `booking.py` | AD-3, AD-6, AD-14 |
| R23 trust pages, privacy notice before booking | `views/tourist.py`, templates | Conventions; launch gate |
| R24 domain, hosting, backups, email | settings, PythonAnywhere, Brevo | AD-12, AD-13 |

## Deferred

- Launch gate (ticket: OQ-5–OQ-11, OQ-13 answered): a launch checklist in epic 5, not code.
- Retention periods (prd OQ-8): anonymize, never delete (AD-3), once the lawyer sets them.
- Turkish for office pages (prd OQ-3): no i18n setup now.
- Office calendar view, owner list filters, self-service password reset: later, on the same services.
- More than one user per office: `Office.user` becomes a foreign key when needed.
- Cloud photo storage or off-site automatic backups: if disk nears 5 GB or weekly downloads prove unreliable.
- Background email queue: synchronous after commit until volume says otherwise.
- If EU MySQL 8.4 is unavailable: Saeed chooses the Postgres add-on or the US system (affects prd OQ-11).
- If the lawyer rules out the EU system or Brevo (prd OQ-11, OQ-13): host or email provider swapped through environment variables; no rule changes.
- Payments, commission, contact hiding (prd non-goals).
