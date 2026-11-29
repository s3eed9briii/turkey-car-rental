---
title: 'The owner sees and cancels bookings in the admin'
type: feature
ticket: '3'
created: '2026-11-29'
status: done
baseline_revision: '70f6616'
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

**Problem:** The owner sees bookings without office or status, and can only hard-delete them, which breaks AD-3.

**Approach:** The reservations admin lists every booking newest first with office, car, dates, tourist, totals and status, filters by status and office, searches by tourist name or email (R19). Delete is off (AD-3); an owner-only "Cancel selected bookings" action calls `booking.cancel_reservation(by=OWNER)`, which frees the dates and emails both sides once (R22). The cancel token is hidden.

## Boundaries & Constraints

**Always:** AD-3, AD-6; offices can't cancel. **Never:** no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `admin.py` -- ReservationAdmin list, filters, cancel action, no delete
- [x] `tests/test_admin.py` -- v1 delete test replaced by cancel; search; token hidden

**Acceptance Criteria:**
- Given a booking, when the owner cancels it, then both sides get one email and the dates are free; again: nothing; no delete exists.

## Implementation Notes

- v1's "delete frees the car" test was replaced by "cancel frees the car" (AD-3 says bookings are never deleted).

## Plan Change Log

## Review Triage Log

- Reviewed with the epic (1 lens): fixes went to story 4.5.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (240)
