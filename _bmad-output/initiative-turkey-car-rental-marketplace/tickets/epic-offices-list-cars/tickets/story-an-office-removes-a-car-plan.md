---
title: 'An office removes a car'
type: feature
ticket: '4'
created: '2026-11-29'
status: done
baseline_revision: '4418974'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** An office cannot take a car off the site.

**Approach:** `offices.remove_car(car, by, reason)` (AD-14) locks the car row, acts only on an active car, refuses an office's removal while `booking.has_future_bookings(car)`, and records `removed_by`, `removed_reason`, `removed_at`. The car's edit page offers "Remove this car" leading to a confirm page; removed cars leave the tourist site (listed()) and stay read-only to the office.

## Boundaries & Constraints

**Always:** AD-1, AD-3 (bookings never deleted), AD-4, AD-14; EXPERIENCE copy and confirm step.

**Never:** no owner admin action yet (epic 4 uses the same service with `by=OWNER`); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migration -- removed_by, removed_reason, removed_at
- [x] `booking.py` -- has_future_bookings
- [x] `offices.py` -- remove_car
- [x] views, urls, `car_remove.html`, edit page link
- [x] tests

**Acceptance Criteria:**
- Given a car without future bookings, when the office confirms, then it is removed and gone from the tourist list.
- Given a car with a future booking, then "This car has future bookings. Contact us to remove it." and it stays.

## Implementation Notes

- "Future booking" = a reservation whose return day is today or later in Istanbul, so a rental in progress counts. Epic 4 adds cancelled bookings, which will not count.
- A GET only shows the confirm page; only POST removes.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit f005fdd), 4 findings, all fixed in the story 2.5 commit: `has_future_bookings` follows AD-1 (`return_date > today`; a booking returned today no longer blocks removal); any remover other than the owner gets the future-bookings check, unknown values raise; `make_first` re-reads the photo under the lock; boundary, owner-status and full-car tests added.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (179)
