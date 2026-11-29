---
title: 'The owner removes a listing with a reason'
type: feature
ticket: '4'
created: '2026-11-29'
status: done
baseline_revision: '7201915'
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

**Problem:** The owner can't take a bad listing off the site.

**Approach:** An owner-only admin action on cars shows a page asking for one reason, then calls `offices.remove_car(car, by=OWNER, reason)` for each selected car; the car leaves the tourist site at once, its confirmed bookings stay valid (AD-3), and the office is emailed the reason (R20).

## Boundaries & Constraints

**Always:** AD-3, AD-6, AD-10, AD-14. **Never:** no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `offices.remove_car` -- queue `car_removed_by_owner` for owner removals
- [x] `notifications.py` + `emails/car_removed.txt`
- [x] `admin.py` + `admin/rentals/car/remove_reason.html` -- action with an intermediate page
- [x] tests

**Acceptance Criteria:**
- Given a car with a future booking, when the owner removes it with a reason, then it is gone from the tourist list, the booking stays confirmed, and the office gets the reason by email.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- Reviewed with the epic (1 lens): fixes went to story 4.5.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (244)
