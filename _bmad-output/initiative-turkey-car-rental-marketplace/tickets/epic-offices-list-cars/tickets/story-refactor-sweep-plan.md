---
title: 'Refactor sweep'
type: refactor
ticket: '6'
created: '2026-11-29'
status: done
baseline_revision: '2cc5941'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Stories 2.1–2.5 left races, a slow car list and small inconsistencies.

**Approach:** Scoped from an epic-wide review (all of epic 2 since bcac492) plus deferred items: fix its bugs, tidy, and add one end-to-end test of the office car flow.

## Boundaries & Constraints

**Always:** tourist behaviour unchanged; all tests pass. **Never:** new features.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `offices.save_car_edit` -- an edit takes the car lock, re-checks it can change, writes only the form's fields (an edit can't bring back a removed car)
- [x] `booking.add_block` / `remove_block` -- refuse inside the lock when the car was removed or its office paused
- [x] `booking.with_availability` -- the car list checks every car in one query, from the same Q rules as `is_available` (was 2 queries per car; deferred from 2.1)
- [x] `offices.remove_car` -- checks the remover before anything else
- [x] `Car.can_change` / `read_only_reason` -- one rule for every office car page; `_own_car`, `_active_car`, `_to_photos` helpers
- [x] `USERNAME_MAX` defined once in models; field order, docstrings, imports, story numbers in comments, blank lines
- [x] `tests/test_car_journey.py` -- add car, photo, block, unblock, remove, end to end; tests for each fix

**Acceptance Criteria:**
- All tests pass and the add car, photo, block and remove flow works end to end.

## Implementation Notes

- Deferred from 2.1, still open: a test that migration 0011 deletes v1 cars with bookings (it ran on the local database; production starts empty).
- For epic 5: `select_for_update(of=...)` needs MySQL (PythonAnywhere), not MariaDB; `/media/` needs a static mapping.
- Open for Saeed: cars with no photo are listed with a grey box.

## Plan Change Log

## Review Triage Log

- Epic review (1 lens): 4 bugs fixed (edit race, block re-check, N+1, remover order); 8 cleanups done.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (198)
