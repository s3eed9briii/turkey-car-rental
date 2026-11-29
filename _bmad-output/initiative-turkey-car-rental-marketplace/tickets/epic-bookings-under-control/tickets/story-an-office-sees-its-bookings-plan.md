---
title: 'An office sees its bookings'
type: feature
ticket: '2'
created: '2026-11-29'
status: done
baseline_revision: '998fafd'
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

**Problem:** An office learns about bookings only by email.

**Approach:** The office home lists up to 10 upcoming bookings (not yet returned), soonest first, with car, pickup, return, tourist name, email, total and status; `/office/bookings/` lists all upcoming ones, then past ones newest first. Only this office's cars (AD-4), read from the snapshot (AD-8). A paused office still sees them.

## Boundaries & Constraints

**Always:** AD-4, AD-8; EXPERIENCE table (cards on a phone). **Never:** offices can't cancel (R22); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `views/office.py`, `office_urls.py` -- home bookings, bookings page
- [x] `bookings_table.html`, `bookings.html`, home section
- [x] tests

**Acceptance Criteria:**
- Given bookings of two offices, then each office sees only its own, upcoming first, with status.

## Implementation Notes

- "Upcoming" = return day today or later, so a rental in progress stays at the top.

## Plan Change Log

## Review Triage Log

- Reviewed with the epic (1 lens): fixes went to story 4.5.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (238)
