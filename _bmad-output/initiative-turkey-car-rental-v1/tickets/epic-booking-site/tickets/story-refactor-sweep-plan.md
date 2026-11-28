---
title: 'Refactor sweep'
type: refactor
ticket: '10'
created: '2026-11-28'
status: built
baseline_revision: '0919c28c171fd6a28da220c31aa91e22663e22c9'
route: full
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

**Problem:** Eight stories in a row left the code working but untidy: one 800-line test file with the same "today is 1 Dec" setup copied into six classes, two nearly identical field templates, a redundant form check, and template logic for "which field gets focus" repeated in two pages. That makes the next change (going live, real photos) harder to read and easier to break.

**Approach:** Cleanup only, with no change in what any page does: split the tests by area into a `rentals/tests/` package with shared helpers, merge the two field templates into one, move the first-error focus choice into the forms, and drop dead code. All 71 tests must still pass, unchanged in what they assert.

## Boundaries & Constraints

**Always:** behaviour, copy, URLs, HTML structure the tests rely on, and styling stay the same; the test count stays 71 and every assertion keeps its meaning; each change is small enough to read in one sitting; comments stay beginner-friendly.

**Never:** no new features or fixes of behaviour (anything found that changes behaviour becomes a new story, noted in the epic); no change to `booking.py`, `pricing.py`, models or migrations; no CSS restyling; no new dependencies.

</frozen-after-approval>

## Code Map

- `rentals/tests.py` (799 lines, 13 classes) → `rentals/tests/` package:
  - `helpers.py`: the date constants `FRI_4`…`TUE_8`, `car_list_url`, `error_under`, and a `PinnedTodayMixin` that pins `timezone.localdate` to 1 Dec 2026 (today copied into the `setUp` of `CarAvailabilityTests`, `CarCardPriceTests`, `BookingFormTests`, `ConfirmationPageTests`, `OwnerAdminTests`).
  - `test_cars.py` (sample cars, car list terms), `test_design.py` (base design), `test_booking.py` (pricing, rule, simultaneous), `test_search.py` (search, car list needs dates), `test_car_list.py` (availability, prices on cards), `test_reserve.py` (booking form), `test_confirmation.py`, `test_admin.py`.
  - Each file imports only what it uses.
- `rentals/templates/rentals/date_field.html` + `text_field.html` → one `field.html` taking `type` and optional `autocomplete`; update `search.html` and `reserve.html`.
- `search.html` and `reserve.html` each branch over `form.X.errors` to give only the first failing field `autofocus`. Replace with a `first_error_field` property on a small `FirstErrorMixin` in `forms.py`, used by both forms; templates pass `autofocus=` by comparing names.
- `rentals/forms.py` `ReservationForm.clean_name` -- redundant: `CharField` strips spaces by default, so "   " already fails `required` with the same message. Remove.
- `rentals/views.py` -- `search` repeats `urlencode` building that `dates_query` already does; use it. Keep function views.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/tests/` -- split and share helpers; delete `rentals/tests.py` -- readable tests
- [ ] `rentals/templates/rentals/field.html` -- merge the two field includes -- one source of field markup
- [ ] `rentals/forms.py`, `search.html`, `reserve.html` -- `first_error_field`; drop `clean_name` -- simpler templates
- [ ] `rentals/views.py` -- reuse `dates_query` in `search` -- no duplicate URL building

**Acceptance Criteria:**
- Given the cleanup, when `manage.py test rentals` runs, then 71 tests pass.
- Given the cleanup, when Saeed searches, books a car and opens the confirmation in the browser, then every page looks and behaves as before.

## Implementation Notes

- Implemented directly in the parent session.
- Tests: split by cutting the old file at its story sections; the five copied "pin today" blocks became `PinnedTodayMixin` in `helpers.py`; in-function imports (`User`, `Client`) moved to file tops; an import check found no unused names. 71 tests before and after; a sorted line-by-line comparison shows only imports, docstrings, section comments and the mixin swap differ.
- `field.html` replaces `date_field.html` and `text_field.html`; `FirstErrorMixin.first_error_field` replaces the per-template `{% if form.X.errors %}` branching; `SearchForm.focus_fields` keeps the city select out of focus, as before.
- `ReservationForm.clean_name` removed: `CharField` strips spaces, so "   " still fails `required` with the same message.
- Task 4 as written was already done at baseline (`search` has used `dates_query` since story 7). The same cleanup intent was applied to the real duplicate instead: the "back to Search with the same query" redirect repeated in `car_list` and `reserve` is now `back_to_search(request)`.
- `git diff --stat` against the baseline: nothing under `rentals/static/`, `rentals/migrations/`, `booking.py`, `pricing.py` or `models.py`.
- Browser check at 375px: Search with a past pickup shows the same error with pickup focused; car list, booking form (name and email `autocomplete` kept, date fields without it) and pages look as before.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 0 medium, 4 low, 0 false, 0 maybe-false; 1 rejected, 3 handled. 71 tests pass.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| Task 4 replaced by `back_to_search` without a record | low | documented | Behaviour identical (same two inlined lines); recorded in Implementation Notes above. |
| `CarCardPriceTests.setUp` only calls `super()` | low | patch | Removed; the mixin's `setUp` runs directly. |
| Moved focus logic (taken car + field error; city-only error) had no test | low | patch | Assertions added to two existing tests (count stays 71): only the alert is focused; a city-only error focuses nothing. Removing the `None if unavailable` guard now fails a test (checked). |
| Date inputs render one extra whitespace-only line inside the tag | low | rejected | Parsed DOM and attributes identical; fixing it would shift whitespace in the text inputs instead. |
| Acceptance criterion 2 had no recorded evidence | low | documented | Browser check recorded above. |

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: 71 tests pass
- `git diff --stat` -- expected: no change under `rentals/static/`, `rentals/migrations/`, `booking.py`, `pricing.py`, `models.py`

**Manual checks (if no CLI):**
- Search with a past date, list, booking form with a bad email, confirmation: same as before.
