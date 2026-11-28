---
title: 'Car cards show prices, terms and photo slots'
type: feature
ticket: '6'
created: '2026-11-28'
status: built
baseline_revision: '032ba007d21cb765f48c6a5804c1213f8be3fbe3'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The car cards show no prices, so a tourist cannot compare cars on cost (R4, R5, R6), and the terms and card layout still differ from the approved mockup (R7, photo slots).

**Approach:** Fill each card like the mockup: a grey 16:9 photo slot on top, the price block (daily rate and trip total, each in TRY with "≈ $" below), the four terms as a labelled two-column list, and the note "Prices in USD are approximate." once under the date summary. Every price comes from story 2's `pricing` module, so the list shows exactly what a booking will store.

## Boundaries & Constraints

**Always:** prices only through `pricing.trip_total_try` and `pricing.try_to_usd` (rate from `TRY_PER_USD`); TRY with a thousands separator ("1,450 TRY / day", "2,900 TRY"); USD as "≈ $34" whole dollars; labels "Daily rate", "Total · 2 days" (singular "1 day"), "Terms"; terms as Deposit / Fuel / Mileage / Included rows; the USD note appears once on the car list wherever prices are; unavailable cards keep prices and terms at full contrast and dim only the photo slot (grayscale, 0.55 opacity); the placeholder photo slot is a plain grey studio sweep (DESIGN.md `photo-slot`), decorative and hidden from screen readers, with no "Sample photo slot" tag or caption; styles from DESIGN.md `price-block`, `usd-note`, `terms-list`, `photo-slot`.

**Never:** no real photos or image upload (Saeed adds them later); no booking form or Reserve action (story 7); no change to `pricing.py`, `booking.py` or models; no JavaScript.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| 2-day prices | Corolla, 4 → 6 Dec, rate 43 | "1,450 TRY / day", "≈ $34"; "Total · 2 days", "2,900 TRY", "≈ $67" | No error expected |
| 1-day label | 4 → 5 Dec | "Total · 1 day", total equals the daily rate | No error expected |
| Rate change | rate set to 50 | Corolla daily "≈ $29", total "≈ $58" | No error expected |
| USD note | any list | "Prices in USD are approximate." exactly once | No error expected |
| Terms | Corolla | Deposit 5,000 TRY, Fuel Full-to-full, Mileage Unlimited, Included Basic insurance | No error expected |
| Unavailable card | Corolla booked over the dates | Prices and terms still shown; photo slot dimmed | No error expected |

</frozen-after-approval>

## Code Map

- `rentals/views.py` `car_list` -- loop already sets `car.available`; add `car.daily_usd`, `car.total_try`, `car.total_usd` from `pricing`.
- `rentals/templatetags/rentals_extras.py` -- new `thousands` filter (`f"{value:,}"`) so templates show "1,450"; `rentals/templatetags/__init__.py`.
- `rentals/templates/rentals/car_list.html` -- both card branches: photo slot first, card head, price block, terms `<dl>`, Reserve; USD note after the date summary. Extract the shared card body into `rentals/car_card_body.html` so the two branches don't repeat it.
- `rentals/static/rentals/site.css` -- `.photo-slot` (16:9, bleeds over card padding, top corners `--rounded-md`, 1px rule below, gradient from the `--photo-backdrop-*` tokens, soft floor shadow), dimmed in `.car-card-unavailable`; `.price-block` (two columns between 1px rules, vertical divider), `.amount`, `.amount small`, `.usd`; `.usd-note`; `.terms` label + `dl` grid. Replace the plain `.car-card .terms` list rules.
- Mockup lines 109, 128–139, 200–213 -- the CSS to match; lines 296–310 the markup.
- `rentals/tests.py` -- story 1/3 tests assert "Deposit: …" lines; update them to the new term rows. Add price tests.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/views.py` -- per-car prices from `pricing` -- one source for every number
- [ ] `rentals/templatetags/` -- `thousands` filter -- readable lira amounts
- [ ] `rentals/templates/rentals/car_list.html`, `car_card_body.html` -- mockup card layout and USD note -- what Anna compares
- [ ] `rentals/static/rentals/site.css` -- photo slot, price block, terms, USD note -- matches the mockup
- [ ] `rentals/tests.py` -- update term assertions; one test per matrix row -- proves R4–R7

**Acceptance Criteria:**
- Given 4 → 6 Dec, when Saeed opens the car list on a phone, then each card shows a grey photo area, the daily rate and 2-day total in TRY with "≈ $" amounts, and the four terms, matching the mockup's card.
- Given `TRY_PER_USD` is changed in settings, when the list reloads, then every "≈ $" amount follows the new rate.

## Implementation Notes

- Implemented directly in the parent session (coding subagent unavailable under the usage limit).
- The shared card body (photo slot, head with status, price block, terms) is `car_card_body.html`; the two branches in `car_list.html` add only Reserve and, when unavailable, the red message.
- Story 1's car-list test now checks each card's own `<dt>`/`<dd>` term rows instead of "Deposit: …" lines.
- Checked in the browser at 375px and 1280px against the mockup: photo slot, price block, terms, USD note; the unavailable Hyundai i20 keeps prices and terms with a faded photo slot.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 0 medium, 5 low, 0 false, 0 maybe-false. All patched; 49 tests pass and the list was rechecked at phone width.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| `.price-block p { margin: 0 }` outranked `.amount`'s 3px top gap | low | patch | Reset only `.price-block .label`; `.amount` is `margin: 3px 0 0`, `.usd` `margin: 0`. |
| USD note sat 16px under the summary rule (mockup 8px) because margins collapsed | low | patch | Date summary bottom margin is 6px, so the note's 8px wins, as in the mockup. |
| Photo slot bottom gap 16px vs the mockup's 14px | low | patch | Now 14px. |
| Floor shadow smaller, higher, fainter and pure black vs the mockup | low | patch | Now the mockup's ellipse 46% 9% at 50% 80%, ink colour at 0.10. |
| Stale "come in stories 5-6" comment above the car list | low | patch | Comment updated. |

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass

**Manual checks (if no CLI):**
- `/cars/?pickup_date=2026-12-04&return_date=2026-12-06` at phone and laptop width next to the mockup's car list.
