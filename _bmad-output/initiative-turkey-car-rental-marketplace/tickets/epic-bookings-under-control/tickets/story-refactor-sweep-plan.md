---
title: 'Refactor sweep'
type: refactor
ticket: '5'
created: '2026-11-29'
status: done
baseline_revision: 'f104850'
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

**Problem:** Stories 4.1–4.4 left small gaps found by an epic-wide review.

**Approach:** Fix them, tidy, and add an end-to-end test (book, cancel, office and owner see it).

## Boundaries & Constraints

**Always:** all tests pass. **Never:** new features.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] after an owner cancel, replies to both emails go to the owner (`Reservation.cancelled_by_owner`)
- [x] the owner's cancel action skips bookings already over
- [x] the office home shows only confirmed upcoming bookings; the bookings page shows every status
- [x] admin: `OwnerActionsMixin` (one owner rule), `select_related("office")` on the remove-listing page, reason length from the model, settings order
- [x] `TooLateToCancel` takes no unused value
- [x] tests for each fix and the epic end to end

**Acceptance Criteria:**
- All tests pass and the book, cancel, office list and owner cancel flow works end to end.

## Implementation Notes

- Kept `booking.last_cancel_day` (AD-9 names it as the one cut-off), now a thin wrapper.
- Not done: pagination of the office bookings page (fine at launch size); the reason page's "Keep them" link drops list filters.

## Plan Change Log

## Review Triage Log

- Epic review (1 lens): 3 bugs fixed, 5 of 7 cleanups done.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (248)
