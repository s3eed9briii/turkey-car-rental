---
title: 'Tracer: an office applies and the owner sees it in the admin'
type: feature
ticket: '1.2'
created: '2026-11-29'
status: built
baseline_revision: '1601feaef4c204ae064b79c572323cfd7c6a657f'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Rental offices have no way to join, and the owner has no list of offices.

**Approach:** Add the `Office` model, a public `/office/apply/` page that stores an "applied" office, a thank-you page, and a read-only-status admin list of offices with status and permit number. First slice through model → view → admin; emails come in story 3, approval in story 4.

## Boundaries & Constraints

**Always:** status is a `TextChoices` (`applied/approved/rejected/suspended`), set to `applied` on apply and not editable in the admin (AD-14: `offices.py` owns transitions, story 4); application email lower-cased and unique, a duplicate (any case) refused with a friendly message; EXPERIENCE.md copy ("List your cars", "We check every office before it goes live.", "Thanks. We'll email you when your office is approved."); post-redirect-get; Graphite & Lime look and the v1 form pattern (label above, error under, focus on first error); URL names in the `office:` namespace.

**Never:** no email (story 3); no user, login or approval (stories 4–5); no `Car.office` (epic 2); no new dependencies.

</frozen-after-approval>

## Code Map

- `rentals/models.py` -- add `Office` (name, address, phone, email unique, permit_number, status, created_at).
- `rentals/migrations/0004_office.py` -- generated.
- `rentals/forms.py` -- `OfficeApplyForm` (ModelForm + FirstErrorMixin), friendly errors, email lower-cased, duplicate check.
- `rentals/views/office.py` -- `apply`, `apply_done`; `views/__init__.py` docstring.
- `rentals/office_urls.py` + `carrental/urls.py` -- `/office/` with namespace `office`.
- `rentals/templates/office/apply.html`, `apply_done.html` -- extend `rentals/base.html`, reuse `rentals/field.html`.
- `rentals/admin.py` -- `OfficeAdmin`: list name, status, permit number, email, phone, applied date; filter by status; search; status read-only; no add.
- `rentals/tests/test_office_apply.py` -- new tests.

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migration -- Office model
- [x] `forms.py` -- apply form
- [x] `views/office.py`, `office_urls.py`, templates -- apply and thanks pages
- [x] `admin.py` -- offices list
- [x] `tests/test_office_apply.py` -- proves R1 (store) and R5 (list)

**Acceptance Criteria:**
- Given the apply page, when a valid form is posted, then an office with status "applied" and the lower-cased email is stored and the thanks page shows.
- Given an office applied with `Mehmet@Example.com`, when another applies with `mehmet@example.com`, then it is refused under the email field and nothing is stored.
- Given an empty form, when posted, then each field shows its error and focus goes to the first.
- Given the admin, when the owner opens Offices, then each office shows its status and permit number, and status cannot be edited.

## Implementation Notes

- `Office.save()` lower-cases the email, so the apply form and the admin both store it lower-cased; the form refuses a duplicate with `iexact`, and the database unique rule catches a same-moment race (re-raised if the clash is not the email).
- The view binds the form on every POST: an empty POST (no fields) was unbound and showed no errors; found by a test.
- Added a shared `.lead` style for the intro line under a heading.
- Browser check at 375px: empty submit shows all five errors, a valid one lands on the thanks page. One local dev office ("Sample Office (dev)") was left in db.sqlite3 for the admin.
- 90 tests pass (12 new).

## Plan Change Log

## Review Triage Log

- Quick review (1 lens), 5 findings, all fixed: admin could store an upper-case email (now lower-cased in `save()`); duplicate check now `iexact`; only an email clash is reported as a duplicate; admin status test asserts the save succeeded, plus an admin lower-case test; race test now hits the real unique constraint.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py makemigrations --check --dry-run` -- expected: no changes
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
