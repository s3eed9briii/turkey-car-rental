---
title: 'A booking stores what the tourist saw, and the confirmation shows the office'
type: feature
ticket: '1'
created: '2026-11-29'
status: done
baseline_revision: '1fd8d34'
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

**Problem:** A booking only points at its car, so an office edit would change what the tourist booked, a tourist could be booked at a price never shown, and the confirmation doesn't say where to collect the car.

**Approach:** AD-8: `Reservation` copies the car name, transmission, deposit, fuel, mileage, included and the office's name, address, phone and email; the booking form posts the total it showed and `create_reservation` raises `PriceChanged` ("The price changed; please check it again.") when it differs, after which the page shows the new price with the details kept. AD-9: each booking gets a unique `cancel_token`. `status` (confirmed/cancelled) is added; only confirmed bookings block dates. The confirmation shows the snapshot, the office's address and phone (R14), the terms and the car's first photo.

## Boundaries & Constraints

**Always:** AD-8, AD-9, AD-13 (new unique column: nullable, filled, then unique); confirmation reads only the snapshot.

**Never:** no emails (3.2), no cancel page (epic 4); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migrations 0016–0018 -- snapshot fields, status, cancel_token
- [x] `booking.py` -- PriceChanged, snapshot, only confirmed bookings overlap
- [x] `forms.py`, `views/tourist.py`, `reserve.html` -- shown total, price-changed state
- [x] `confirmation.html` -- office, terms, photo
- [x] tests -- `helpers.book()` passes the shown total; snapshot tests

**Acceptance Criteria:**
- Given a booking, when the office edits the car or its phone, then the booking keeps what was booked.
- Given a total that changed, then the booking is refused with the price-changed message and the new price.
- Given the confirmation, then it shows the office's name, address and phone.

## Implementation Notes

- A missing or edited `shown_total_try` counts as a changed price (strict on purpose).
- Price check runs before the dates check, so a tourist sees the new price first.
- Old bookings (local only) got their snapshot copied from the car as it is now (migration 0017).
- Confirmation copy now says "Pay the office when you collect the car."

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit 17ba38a), 4 findings, fixed in the story 3.2 commit: a field error after a price change now also shows the price-changed alert; dates are checked before price (a taken car never says "price changed" first); reservation admin docstring no longer claims delete cancels (epic 4 replaces delete); tests for the hidden total on GET and on errors, and cancelled bookings in every check. Not done: a test for data migration 0017 (production starts empty).

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (206)
