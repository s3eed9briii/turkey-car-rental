---
title: 'An office blocks and unblocks dates'
type: feature
ticket: '5'
created: '2026-11-29'
status: done
baseline_revision: 'f005fdd'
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

**Problem:** An office cannot close a car for service or its own customers.

**Approach:** `Block(car, first_day, last_day)` (both days included). `booking.py` owns blocks (AD-1): `add_block` and `remove_block` lock the car row; `overlapping_blocks` uses the same half-open rule (AD-2) by treating a block as [first_day, last_day + 1); `is_available` (no booking, no block) is the one check the car list, the booking page and `create_reservation` use. The car's "Block dates" page lists upcoming blocks and adds new ones; a block over a booking is refused with "These dates have a booking."; removing a block has a confirm step.

## Boundaries & Constraints

**Always:** AD-1, AD-2, AD-4; EXPERIENCE copy ("Block dates", "First day", "Last day", "These dates have a booking."); read-only for removed cars and paused offices.

**Never:** no calendar view (later); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migration -- Block
- [x] `booking.py` -- overlapping_blocks, is_available, add_block, remove_block
- [x] `views/tourist.py` -- is_available everywhere
- [x] `forms.py`, views, urls, `car_blocks.html`, `block_remove.html`
- [x] tests

**Acceptance Criteria:**
- Given a block, then the car shows "Not available for these dates" and can't be booked for overlapping dates; a car can be returned on the block's first day and picked up the day after its last.
- Given a booking, when a block overlaps it, then "These dates have a booking."
- Given a removed block, then the car is free again.

## Implementation Notes

- A block on the day a booking is returned is allowed (the car comes back that morning); a block on its pickup day is refused.
- Past blocks are hidden from the page; they stay in the database.
- Phone layout: date fields in a row may now shrink (`min-width: 0`), which also helps the search page on small phones.

## Plan Change Log

## Review Triage Log

- Reviewed together with the epic (1 lens, after commit 2cc5941): the overlap maths is correct; status re-checks inside the block lock went to story 2.6.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (193)
