---
title: 'Refactor sweep'
type: refactor
ticket: '4'
created: '2026-11-29'
status: done
baseline_revision: '687e0ab'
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

**Problem:** Stories 3.1–3.3 left small gaps found by an epic-wide review.

**Approach:** Fix them, tidy, and add an end-to-end test across two offices.

## Boundaries & Constraints

**Always:** behaviour visible to tourists unchanged except the fixes; all tests pass. **Never:** new features.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] private booking page: `never_cache` and `X-Robots-Tag: noindex, nofollow`
- [x] resend never re-sends "your car is booked" for a cancelled booking; office emails (and replies to the office) use the office's current address; `booking_received` is rebuilt on resend
- [x] `Reservation.last_cancel_day` and `Reservation.copy_snapshot(car)`; `REBUILT_ON_RESEND` maps kind to (function, subject); no lazy import
- [x] `tests` -- two-office search, book, emails, confirmation end to end; tests for each fix

**Acceptance Criteria:**
- All tests pass and the search, book, email and confirmation flow works across two offices.

## Implementation Notes

- The booking snapshot keeps the office email at booking time (shown to nobody); emails use the current one.

## Plan Change Log

## Review Triage Log

- Epic review (1 lens): 3 issues fixed; cleanups done except `_day` (kept: the subject is built in Python, not a template).

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (222)
