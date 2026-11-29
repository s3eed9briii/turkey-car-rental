---
title: 'A tourist cancels through the private link'
type: feature
ticket: '1'
created: '2026-11-29'
status: done
baseline_revision: 'c36ad0a'
route: full
route_source: auto
risk: medium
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

**Problem:** A tourist whose plans change can't cancel, and the office keeps a car blocked for nobody.

**Approach:** `booking.cancel_reservation(reservation, by)` (AD-3) locks the car row, re-reads the booking, does nothing if it is already cancelled, refuses a tourist from the pickup day on (`TooLateToCancel`), sets status, `cancelled_by` and `cancelled_at`, and queues one email to each side. The private booking page offers "Cancel booking" with a confirm page until the end of `last_cancel_day`; afterwards it shows "Online cancellation ended. Please call the office: [phone]."

## Boundaries & Constraints

**Always:** AD-1, AD-3, AD-9 (one cut-off), AD-10; EXPERIENCE copy; reservations never deleted.

**Never:** no owner action yet (4.3 uses the same service); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migration -- cancelled_by, cancelled_at, `tourist_can_cancel`
- [x] `booking.py` -- cancel_reservation, TooLateToCancel
- [x] `notifications.py` + templates -- booking_cancelled_to_tourist / _to_office
- [x] views, urls, `booking.html`, `booking_cancel.html`
- [x] tests

**Acceptance Criteria:**
- Given the day before pickup, when the tourist confirms, then the booking is cancelled, the dates are free and both sides get one email.
- Given a second cancel, then nothing changes and nothing is sent.
- Given the pickup day, then the page shows the office's phone and nothing changes.

## Implementation Notes

- The owner may cancel at any time (R22); emails say "by Istanbul Car Rental" then.
- The office's cancellation email is rebuilt on resend (current office address); the tourist's is sent as stored.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit 998fafd), 3 minor findings, fixed in the story 4.2 commit: an owner cancel email's replies go to the owner; unused context removed; more tests, one of which found a real bug (a second cancel POST showed "Your booking is cancelled." again; now only a real cancel does).

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (229)
