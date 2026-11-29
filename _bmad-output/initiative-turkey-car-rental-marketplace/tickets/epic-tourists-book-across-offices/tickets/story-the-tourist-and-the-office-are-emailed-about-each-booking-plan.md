---
title: 'The tourist and the office are emailed about each booking'
type: feature
ticket: '2'
created: '2026-11-29'
status: done
baseline_revision: '17ba38a'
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

**Problem:** After booking, nobody is told: the tourist has no record and the office doesn't know a car is booked.

**Approach:** `create_reservation` queues two emails after commit (AD-10): `booking_confirmed` to the tourist (car, dates, total, office name, address and phone, terms, private link with the last free-cancel day from `booking.last_cancel_day`; replies go to the office) and `booking_received` to the office (car, dates, total, tourist's name and email; replies go to the tourist). The private link opens `/booking/<token>/`, a read-only booking page (cancelling arrives in epic 4). Both are logged with the reservation; the link is never stored and is rebuilt on resend.

## Boundaries & Constraints

**Always:** AD-9 (one cut-off function), AD-10; reply-to per email.

**Never:** no cancel action (epic 4); no HTML email; no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migration -- EmailLog.reservation, EmailLog.reply_to
- [x] `notifications.py` + templates -- booking_confirmed, booking_received
- [x] `booking.py` -- queue both; last_cancel_day
- [x] `urls.py`, `views/tourist.py`, `booking.html`, shared `booking_summary.html`
- [x] tests

**Acceptance Criteria:**
- Given a booking, then exactly two emails go out after commit with the content above; a refused booking sends none.
- Given the log, then the private link is not in any stored body.

## Implementation Notes

- Subjects use "Fri 4 Dec" built by hand (`%-d` doesn't work on Windows).
- The confirmation page and the private booking page share `booking_summary.html`.

## Plan Change Log

## Review Triage Log

- Reviewed with the epic (1 lens): fixes went to story 3.4.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (216)
