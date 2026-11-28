---
title: 'The owner sees all reservations in the admin'
type: feature
ticket: '9'
created: '2026-11-28'
status: built
baseline_revision: '2c973084d2d8d587988bc70b920e95407f8ef2a1'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Reservations are saved but Saeed cannot see them anywhere (R11), and the agreed way to cancel one (delete it in the admin, freeing the dates) does not exist yet.

**Approach:** Register reservations in Django's built-in admin behind Saeed's single owner login: a list with car, dates, name, email and both totals, newest first, searchable by name or email and filterable by car. Reservations are read-only there apart from delete, so the admin can never create or move a booking around the overlap rule. Saeed creates the owner login himself with `createsuperuser`.

## Boundaries & Constraints

**Always:** Django admin's default look; only a logged-in owner (staff) sees `/admin/`; list columns car, pickup, return, name, email, total TRY, total USD, booked at; delete allowed and frees the car for those dates (the car list then shows it available); add and edit not allowed for reservations; the owner password is chosen and typed by Saeed only.

**Never:** no tourist accounts; no new pages outside the admin; no styling of the admin; no change to `booking.py`, `pricing.py` or models; no Car admin (sample data stays in the seed migration).

</frozen-after-approval>

## Code Map

- `rentals/admin.py` -- empty today; add `ReservationAdmin` with `list_display`, `list_filter = ["car"]`, `search_fields = ["name", "email"]`, `ordering = ["-created_at"]`, `has_add_permission` and `has_change_permission` returning False (view permission stays, so the owner can open a reservation read-only), delete left on.
- `rentals/tests.py` -- add admin tests.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/admin.py` -- register `Reservation` as above -- the owner's list
- [ ] `rentals/tests.py` -- logged out → login page; owner sees every reservation's fields; add and edit refused; deleting a reservation makes the car available on the car list again -- proves R11 and the cancel decision
- [ ] Saeed runs `.venv\Scripts\python manage.py createsuperuser` -- the owner login (human step)

**Acceptance Criteria:**
- Given Saeed is logged out, when he opens `/admin/`, then he sees only the login page.
- Given he logs in, when he opens Reservations, then every booking shows car, dates, name, email and both totals.
- Given he deletes a reservation, when the car list is opened for those dates, then that car is available.

## Implementation Notes

- `ReservationAdmin` in `rentals/admin.py`: list columns, car filter, name/email search, newest first; add and change refused, view and delete allowed.
- Found while testing: with change permission off, Django sends the owner to the admin home after a delete. `response_delete` now returns to the reservations list.
- Tests create a throwaway superuser with a test-only password; Saeed's real owner login is created by him with `createsuperuser` (human step, not done by the agent).
- Verification: `check` clean; 71 tests pass.

## Review Triage Log

Pass 1 (quick): 0 high, 0 medium, 6 low, 0 false, 0 maybe-false. No bug in `admin.py`; all six were test gaps, all patched.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| Owner-list test never checked pickup/return dates or "booked at" | low | patch | Checks `cl.list_display` and each row's rendered date, name, email and total cells; `created_at` cells counted. |
| Totals checked for one of two bookings | low | patch | Both rows' TRY and USD cells asserted (2900/67 and 2500/58). |
| `"67"` substring could match anywhere in the page | low | patch | Replaced by `html=True` cell assertions on `td.field-total_usd`. |
| Logged-out test didn't request `/admin/`; assertion on an empty 302 body | low | patch | Requests both `/admin/` and the list; checks the login page shows no booking data. |
| Newest-first order untested | low | patch | Asserts the result order (Ben, then Anna). |
| Delete test didn't prove the car was booked before, nor the redirect | low | patch | Checks the Corolla unavailable before and available after; asserts the redirect (which exposed the admin-home redirect, fixed above). |

## Plan Change Log

## Review Triage Log

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass

**Manual checks (if no CLI):**
- After `createsuperuser`, log in at `/admin/` and see the two local test bookings.
