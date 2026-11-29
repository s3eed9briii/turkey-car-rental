---
title: 'An office adds and edits a car'
type: feature
ticket: '2'
created: '2026-11-29'
status: done
baseline_revision: '8c14b72'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Offices cannot put their cars on the site.

**Approach:** `/office/cars/` lists the office's cars with an "Add a car" button; `/office/cars/new/` and `/office/cars/<id>/edit/` show a one-column `CarForm` (name, transmission, seats, daily TRY price, deposit, fuel policy, mileage limit, what's included). Add and edit use `@office_required(changes=True)` and fetch only through `request.office` (AD-4). After a save, the next page shows "Car saved." A removed car's page is read-only.

## Boundaries & Constraints

**Always:** AD-4; EXPERIENCE copy ("Add a car", "Save car"); friendly errors under fields; existing bookings keep their stored totals.

**Never:** no photos (2.3), no remove (2.4), no blocks (2.5); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `forms.py` -- CarForm
- [x] `views/office.py`, `office_urls.py` -- cars list, add, edit
- [x] templates -- office/cars.html, office/car_form.html, cars table partial, messages
- [x] tests

**Acceptance Criteria:**
- Given an approved office, when it adds a car, then the car is on the tourist list under that office and the edit page says "Car saved."
- Given another office's car id, when opened, then 404.
- Given a suspended office, when it opens add or edit, then 403; the cars list still shows.
- Given an empty or wrong form, then each field shows a friendly error.

## Implementation Notes

- `/office/cars/` list, `/office/cars/new/` (changes=True) and `/office/cars/<id>/edit/` (read-only for a removed car or a paused office; POST then 403). The office is set from `request.office`, never from the form.
- Messages framework shows "Car saved." on office pages.
- The transmission select always sends a value from a browser; its error shows only for a forged value.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit a45f907), 6 findings. Fixed in the story 2.3 commit: read-only page says why (removed car or paused office); reservation admin filters by office; booking page message chosen by key, not a boolean; real CarNotListed test with a paused office; status can't be set through the car form (test). Noted for epic 5: `select_for_update(of=...)` needs MySQL, not MariaDB (PythonAnywhere is MySQL).

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
