---
title: 'The car list shows which cars are free for the dates'
type: feature
ticket: '5'
created: '2026-11-28'
status: built
baseline_revision: '28715e5289cdd0440538dfe4ec9c9662db5e9623'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The car list ignores the chosen dates: it shows no date summary and lists every car as bookable, so a tourist could pick a car that is already reserved (R3).

**Approach:** Show the chosen dates at the top of the car list (summary, days tag, Change dates), and mark each car Available or, when a reservation overlaps the dates, show it greyed with "Not available for these dates" in red and a disabled Reserve button. Availability uses story 2's `overlapping` rule, so the list and the booking rule can never disagree.

## Boundaries & Constraints

**Always:** all 5 cars are always listed in seed order; availability comes only from `booking.overlapping` (back-to-back is free); copy verbatim: "Istanbul · Your dates", "Available", "Not available for these dates", "Reserve", "Change dates"; dates shown as "Fri 4 Dec → Sun 6 Dec"; days tag "2 days" (singular "1 day") from `pricing.rental_days`; the unavailable card per DESIGN.md `car-card-unavailable` (surface-unavailable fill, dashed muted border, no status dot, prices and terms still readable, disabled Reserve, red message below the button); the status dot is the static pixel dot from DESIGN.md `status-dot`, `aria-hidden`, beside the word "Available"; the unavailable card's accessible name says "<car>, not available for these dates"; Change dates returns to Search with both dates filled in and no errors; when every car is taken, all are greyed and no extra message appears; no JavaScript.

**Never:** no prices, USD note, terms restyling or photo slots (story 6); no booking form or link target for Reserve (story 7: Reserve on an available car is a real button with no action yet); no change to `booking.py` rules, `pricing.py` or models.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| No bookings | Fri 4 → Sun 6 Dec | 5 cars, all "Available" with dot and enabled Reserve | No error expected |
| One car booked | Corolla reserved 5 → 7 Dec; list 4 → 6 | Corolla greyed, red message, disabled Reserve; other 4 Available | No error expected |
| Back-to-back | Corolla reserved 1 → 4 Dec; list 4 → 6 | Corolla Available | No error expected |
| All booked | every car reserved over the dates | 5 greyed cards, no extra message | No error expected |
| Summary | 4 → 6 Dec | "Istanbul · Your dates", "Fri 4 Dec → Sun 6 Dec", "2 days" | No error expected |
| One day | 4 → 5 Dec | "1 day" | No error expected |
| Change dates | follow the link | Search shows both dates filled, no errors, no redirect | No error expected |

</frozen-after-approval>

## Code Map

- `rentals/views.py` `car_list` -- has `cars`, `pickup_date`, `return_date`; add per-car availability via `booking.overlapping(car, pickup, return).exists()` (5 cars, 5 small queries), `days` via `pricing.rental_days`, and a `change_dates_url`.
- `rentals/views.py` `search` -- add a "change dates" entry: with `?change=1` plus dates, render an unbound `SearchForm(initial=…)` (dates filled, no validation, no redirect). Keep the existing behaviour for every other query.
- `rentals/templates/rentals/car_list.html` -- replace the `<h1>` area with the date summary (keep one `<h1>`, visually the dates line); cards get the status line or the unavailable treatment and a Reserve button.
- `rentals/booking.py` `overlapping` -- reuse as is.
- `rentals/static/rentals/site.css` -- add `.date-summary`, `.change-dates` (DESIGN `change-dates-link`), `.status` + `.status-dot` pixel grid (mockup lines 120–125), `.car-card-unavailable`, `.unavailable-message`, card head layout; laptop: Change dates at the right of the summary; phone: below it.
- Mockup `key-screens-taxi-signal.html` lines 107–108 (`.summary`), 146–148 (`.card.off`, `.na`), 297 (status markup).
- `rentals/tests.py` -- add tests; keep the 35.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/views.py` -- availability, days, Change dates URL; `search` change mode -- data for the list
- [ ] `rentals/templates/rentals/car_list.html` -- summary and both card states -- what Anna sees
- [ ] `rentals/static/rentals/site.css` -- summary, status dot, unavailable card -- matches the mockup
- [ ] `rentals/tests.py` -- one test per matrix row; disabled Reserve only on unavailable cards; the unavailable accessible name -- proves R3

**Acceptance Criteria:**
- Given a reservation of one car over the dates, when Saeed opens the car list on a phone, then that card is greyed with a dashed border, red "Not available for these dates" and a disabled Reserve, and the other four show the green pixel dot with "Available".
- Given the car list, when he taps Change dates, then Search opens with his dates already filled in.

## Implementation Notes

- Implemented directly in the parent session (coding subagent unavailable under the usage limit).
- Change dates uses `?change=1` on Search, which renders `SearchForm(initial=…)`: dates filled, no validation, no redirect. Search's own submit omits `change`, so normal validation still runs.
- The dates line is the page's single `<h1>`, styled as `typography.body-strong`.
- Browser check at 375px found Change dates stretched full width; switched the summary to a grid (dates + tag, then Change dates on its own line) and rechecked. Laptop: dates, tag, Change dates at the right; cards three across.
- The local `db.sqlite3` lacked story 2's migration; ran `migrate` and added one demo reservation (Hyundai i20, 5 → 7 Dec, demo@example.com) for the visual check.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 0 medium, 4 low, 0 false, 0 maybe-false. All patched; 42 tests pass.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| One-car-booked test counted `disabled` page-wide, never tying it to the Corolla card | low | patch | Added a per-card helper; asserts the Corolla card is the taken one and the other four are free. |
| All-booked test proved "5 greyed cards" only through the view context | low | patch | Each of the 5 rendered cards is checked for the unavailable class, disabled Reserve and message. |
| No-bookings test never checked the status dot | low | patch | Each free card is checked for `status-dot`, "Available" and an enabled Reserve. |
| Back-to-back test used 2 → 4 Dec, not the matrix's 1 → 4 Dec | low | patch | Now 1 → 4 Dec. |

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass

**Manual checks (if no CLI):**
- With one reservation created in the shell, `/cars/?pickup_date=…&return_date=…` at phone and laptop width matches the mockup's car list (greyed card, status dots, summary).
