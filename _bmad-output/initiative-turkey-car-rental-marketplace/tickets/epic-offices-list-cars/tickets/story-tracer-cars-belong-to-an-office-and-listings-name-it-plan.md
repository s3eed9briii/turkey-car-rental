---
title: 'Tracer: cars belong to an office and listings name it'
type: feature
ticket: '1'
created: '2026-11-29'
status: done
baseline_revision: 'bcac492'
route: full
route_source: auto
risk: medium
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Cars belong to nobody, so tourists can't tell who rents a car and offices can't own their cars.

**Approach:** `Car.office` (required) and `Car.status` (active/removed). Migrations follow AD-13: add `office` nullable, delete the v1 sample cars and their reservations, then make it required. `Car.objects.listed()` (active car, approved office) is the only set tourist pages and `create_reservation` use (AD-7); `create_reservation` re-reads the car through it under a row lock. The car card shows "[Office] · Permit [number]" (R7). The office home lists its cars. Shared sample data (`rentals/samples.py`) feeds tests and a local-only `seed_demo` command.

## Boundaries & Constraints

**Always:** AD-1 (car row lock in create_reservation), AD-7, AD-13; tourist behaviour otherwise unchanged; tests keep their meaning with their own sample office.

**Never:** no add/edit/remove car pages (stories 2.2–2.4); no photos; no booking snapshot (epic 3); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migrations 0010–0012 -- Car.office, Car.status, listed()
- [x] `booking.py` -- re-read the car through listed() under a lock
- [x] `views/tourist.py`, `car_card_body.html` -- listed cars only, office line
- [x] `samples.py`, `management/commands/seed_demo.py` -- sample office and cars
- [x] `office/home.html` -- "Your cars" list; `admin.py` read-only car list
- [x] tests -- sample office in v1 tests; listed() rules

**Acceptance Criteria:**
- Given an approved office's active car, then it is on the car list with "[Office] · Permit [number]".
- Given a suspended office or a removed car, then the car is not listed and its booking page is 404, and create_reservation refuses it.
- Given the office home, then it lists the office's own cars only.

## Implementation Notes

- Migrations 0010 (office nullable, status), 0011 (delete cars without office and their reservations), 0012 (office required, written by hand: makemigrations would ask for a default).
- `create_reservation` re-reads the car with `Car.objects.listed().select_for_update()` inside its transaction; the total is computed from that fresh row.
- v1 tests now build their own office through `SampleCarsMixin` (rentals/samples.py); `seed_demo` (DEBUG only) fills a local database.
- Office home "Your cars" is a table that turns into labelled cards under 768px; status tags use words plus colour.
- Local db.sqlite3: migration 0011 removed the v1 sample cars and test bookings; run `manage.py seed_demo` for demo cars.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit 8c14b72), 5 findings. Fixed in the story 2.2 commit: lock only the car row (`select_for_update(of=("self",))`); a car removed or paused mid-booking says "This car is no longer available" (`CarNotListed`); `Car.__str__` names the office, reservation admin selects related. Deferred to the 2.6 sweep: one availability query per car on the list (fine at launch size); a migration test for 0011.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
- `.venv\Scripts\python manage.py makemigrations --check --dry-run` -- expected: no changes
