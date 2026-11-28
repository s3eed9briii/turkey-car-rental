---
title: 'A tourist can search Istanbul by dates'
type: feature
ticket: '4'
created: '2026-11-28'
status: built
baseline_revision: '04dba731f58764ae119e3e0842f48a931fd58aba'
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

**Problem:** A tourist cannot choose a city or dates yet; the home page is a bare car list, so nothing checks R1 (Istanbul only) or R2 (pickup today or later in Istanbul time, return after pickup).

**Approach:** Make a Search page the home page: Istanbul preselected, pickup and return dates, and the "Search cars" button. A valid search goes to the car list for those dates; invalid dates re-render Search with friendly errors under the failing field and the dates kept. The car list moves to its own address and needs valid dates.

## Boundaries & Constraints

**Always:** `TIME_ZONE = "Europe/Istanbul"` and "today" from Django's local date; copy verbatim from EXPERIENCE.md Voice and Tone ("Find a car for your trip", "Istanbul is our only city for now.", "Search cars", "Pick your dates, choose a car, and reserve. No payment is needed to reserve."); error copy "Please pick a pickup date from today onwards" and "Please pick a return date after the pickup date"; server-side validation with a Django form and `novalidate`; native `<input type="date">`; visible labels; errors linked by `aria-describedby`, the first failing field gets `autofocus`; the dates travel in the URL as `pickup_date` and `return_date` (`YYYY-MM-DD`); styles from DESIGN.md components `date-field`, `city-select`, `field-error`, `button-primary`; no JavaScript.

**Never:** no date summary, days tag, Change dates control or availability on the car list (story 5); no prices or photos (story 6); no booking form (story 7); no change to `booking.py`, `pricing.py` or models.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Open home | GET `/` | Search page, Istanbul selected, empty dates | No error expected |
| Valid search | pickup today, return tomorrow | Redirect to the car list URL with both dates | No error expected |
| Past pickup | pickup yesterday | Search re-renders, dates kept | "Please pick a pickup date from today onwards" under pickup |
| Return not after pickup | return = pickup, or before it | Search re-renders, dates kept | "Please pick a return date after the pickup date" under return |
| Missing date | pickup or return empty | Search re-renders | "Please pick a pickup date" / "Please pick a return date" under that field |
| Istanbul midnight | UTC 22:30 on 3 Dec = 01:30 on 4 Dec in Istanbul | 4 Dec allowed as pickup, 3 Dec refused | Error under pickup for 3 Dec |
| Car list without dates | GET the car list with no or bad dates | Redirect to Search; bad dates show their errors there | No crash |

</frozen-after-approval>

## Code Map

- `carrental/settings.py` line 121 -- `TIME_ZONE = 'UTC'` → `'Europe/Istanbul'`; `USE_TZ = True` stays.
- `rentals/forms.py` -- new `SearchForm`: `city` (ChoiceField, one choice `istanbul` / "Istanbul", initial), `pickup_date`, `return_date` (DateField, `DateInput(attrs={"type": "date"})`), custom `required` messages, `clean_pickup_date` against `timezone.localdate()`, `clean` adds the return error to `return_date`.
- `rentals/views.py` -- new `search` view: GET; with no query, an unbound form; with a query, bind it, redirect to `car_list` with the cleaned dates on success. `car_list` reads `pickup_date`/`return_date` through the same form; invalid or missing → redirect to `search` keeping the query string. Pass the dates to the template (story 5 shows them).
- `rentals/urls.py` -- `""` → `search` (name `search`); `"cars/"` → `car_list`.
- `rentals/templates/rentals/search.html` -- new, extends `base.html`; form `method="get"` `novalidate`; city select with hint; pickup and return side by side; errors under fields; "How it works" line.
- `rentals/templates/rentals/base.html` -- wordmark `href="/"` already points at Search; no change.
- `rentals/static/rentals/site.css` -- add `.field`, `.field-row` (two equal columns, 12px gap), `.input` / `.select` (surface, 1px `--text-muted` border, `--rounded-md`, 12px padding, 16px text), CSS chevron on the select, `.input-error` border `--danger`, `.field-error`, `.hint`, `.how`.
- `rentals/tests.py` -- existing car-list tests GET `/` today; point them at the car list URL with valid future dates. Add search tests.

## Tasks & Acceptance

**Execution:**
- [ ] `carrental/settings.py` -- Istanbul time zone -- "today" means today in Istanbul
- [ ] `rentals/forms.py` -- `SearchForm` -- one place for R1/R2 rules and copy
- [ ] `rentals/views.py`, `rentals/urls.py` -- `search` at `/`, car list at `/cars/` guarded by the form -- Search is the home page
- [ ] `rentals/templates/rentals/search.html` -- the Search page per EXPERIENCE.md -- what Anna sees first
- [ ] `rentals/static/rentals/site.css` -- field, select, error and hint styles -- matches the mockup's Search screen
- [ ] `rentals/tests.py` -- move car-list tests to `/cars/?…`; one test per matrix row, the midnight row by patching `django.utils.timezone.now` -- proves R1, R2

**Acceptance Criteria:**
- Given Saeed opens `/` on a phone, when the page loads, then he sees "Find a car for your trip", Istanbul selected with its hint, two date fields side by side and the yellow "Search cars" button, styled like the mockup.
- Given a valid search, when he presses "Search cars", then the car list for those dates opens and its URL carries both dates.

## Implementation Notes

- Implemented directly in the parent session (coding subagent unavailable under the usage limit).
- `city` is `required=False` with `clean_city` defaulting to Istanbul: the car list URL carries only the two dates, and a required city made every car-list request redirect.
- A `date_field.html` include renders each date field with its label, error and `aria-describedby`, so pickup and return stay identical.
- Checked in the browser at 375px and 1280px: Search matches the mockup; a past pickup shows the red error under the field with dates kept; a valid search lands on `/cars/?pickup_date=…&return_date=…`; `?utm_source=x` shows no errors; the laptop column is centred.
- Found while patching: with a city error the hint is not rendered, so `aria-describedby` now points at the error instead of the missing hint.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 2 medium, 7 low, 0 false, 0 maybe-false. All patched; 35 tests pass and the page was rechecked at phone and laptop widths.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| A malformed date (e.g. `2026-13-40`) showed Django's "Enter a valid date." | medium | patch | Added `invalid` messages with the friendly copy; new test. |
| Any query parameter (e.g. `?utm_source=`) bound the form and showed red errors on a first visit | medium | patch | The view binds only when `city`, `pickup_date` or `return_date` is present; new test. |
| A city other than Istanbul made the form invalid with no visible error | low | patch | `invalid_choice` copy "Istanbul is our only city for now." rendered under the select; new test. |
| "How it works" label from the mockup missing; text at 13px instead of 14px | low | patch | Label added; text 14px. |
| Laptop column capped at 480px but not centred | low | patch | `.search-page` wrapper with `margin-inline: auto` holds heading, form and note. |
| Autofocus test only checked the word appeared | low | patch | Helper finds which input has the single autofocus; tests for pickup-only, return-only and both failing. |
| Missing-date test matched copy anywhere and only the both-empty case | low | patch | Checks each error paragraph under its own field, for both, pickup-only and return-only. |
| Stale test name "home page" for the car list | low | patch | Renamed. |
| Imports scattered mid-file and inside `car_list_url` | low | patch | One import block at the top of `tests.py`. |

## Design Notes

Missing-date copy ("Please pick a pickup date", "Please pick a return date") is not in EXPERIENCE.md; it follows its voice and is the smallest default.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass

**Manual checks (if no CLI):**
- `runserver`: `/` at phone width matches the mockup's Search screen; a past pickup shows the red error under the field; a valid search lands on `/cars/?pickup_date=…&return_date=…`.
