---
title: "The booking page shows the car's photos and office"
type: feature
ticket: '3'
created: '2026-11-29'
status: done
baseline_revision: 'ae791c7'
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

**Problem:** The list shows one photo; before booking, a tourist can't see the others or clearly who rents the car.

**Approach:** The reserve page shows the office line ("[Office] · Permit [number]") under the heading and all of the car's photos (first large, the rest in a row), each with alt text "[car], photo [n]".

## Boundaries & Constraints

**Always:** R10, DESIGN.md (6px corners, no shadows). **Never:** no lightbox or JavaScript; no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `reserve.html`, `views/tourist.py`, `site.css` -- photos and office line
- [x] tests

**Acceptance Criteria:**
- Given a car with three photos, then its booking page shows three images with alt text and the office line.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- Reviewed with the epic (1 lens): fixes went to story 3.4.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (217)
