---
title: 'A tourist can fill in the booking form'
type: feature
ticket: '7'
created: '2026-11-28'
status: built
baseline_revision: '2dc660ddc0cb9d6a132d2fe70c7392f62faad6e6'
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

**Problem:** Reserve does nothing, so a tourist cannot book (R8), and the just-booked conflict (R10) has no screen.

**Approach:** Reserve on an available car opens its own booking page for that car and dates: a summary (car, dates, total in TRY and ≈ USD, USD note), name and email, and a Reserve button. Submitting saves through story 2's `create_reservation`; errors re-render with values kept; if the car was just booked by someone else the tourist stays on the form with "These dates aren't available" and a link to the other cars. On success the reservation is remembered in the visitor's session and they are sent to the confirmation page (story 8).

## Boundaries & Constraints

**Always:** save only through `booking.create_reservation`; copy "Please enter your name", "Please enter a valid email", "These dates aren't available", "See other cars for these dates"; heading "Reserve {car name}"; submit label "Reserve"; POST with CSRF, then redirect (reload never books twice); name and email kept after any error; errors under their fields, linked by `aria-describedby`, the first failing field autofocused; the conflict message is a `role="alert"` page message (DESIGN.md `page-message-error`) that receives focus; dates travel in the URL as on the car list and are re-checked with `SearchForm` on every request; reaching the form for an unavailable car shows the conflict state; reaching it without valid dates goes to Search; the confirmation page is found through the session, never through a guessable number in the URL, so no visitor can see another tourist's name or email.

**Never:** no confirmation page design or details (story 8: this story only adds its URL with a minimal page); no email sending; no accounts; no JavaScript; no change to `booking.py` or `pricing.py`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Open form | Reserve on the free Corolla, 4 → 6 Dec | "Reserve Toyota Corolla", summary 2,900 TRY · ≈ $67, empty name and email | No error expected |
| Book | valid name and email | 1 reservation saved with stored totals; redirect to confirmation | No error expected |
| Missing name | name empty | Form again, email kept, nothing saved | "Please enter your name" under name |
| Bad email | "anna@" | Form again, name kept, nothing saved | "Please enter a valid email" under email |
| Just booked | another booking saved between opening and submitting | Form again, values kept, nothing saved | Alert "These dates aren't available" + link to the car list for the same dates |
| Unavailable on open | Reserve URL for an already booked car | Conflict state shown, no save possible | Same alert and link |
| No or bad dates | Reserve URL without valid dates | Redirect to Search | No crash |
| Unknown car | car id that doesn't exist | 404 | Django's not-found page |

</frozen-after-approval>

## Code Map

- `rentals/urls.py` -- add `cars/<int:car_id>/reserve/` → `views.reserve` (name `reserve`) and `reservation/confirmed/` → `views.confirmation` (name `confirmation`).
- `rentals/forms.py` -- add `ReservationForm`: `name` (CharField 100, required message), `email` (EmailField, required and invalid messages "Please enter a valid email").
- `rentals/views.py` -- `car_list` builds a `reserve_url` per available car; new `reserve(request, car_id)`: `get_object_or_404`, dates via `SearchForm(request.GET)` (invalid → redirect to Search), GET renders the form (conflict state if `overlapping(...)` exists), POST validates `ReservationForm`, calls `create_reservation`, catches `BookingUnavailable`, on success stores `request.session["reservation_id"]` and redirects to `confirmation`; minimal `confirmation` view for story 8 to fill in (no session id → Search).
- `rentals/templates/rentals/reserve.html` -- new: heading, summary rows (DESIGN `confirmation-details` rows, no stamp/photo/message), USD note, form with `{% csrf_token %}`, `novalidate`, name and email fields, Reserve button; conflict page message at the top.
- `rentals/templates/rentals/text_field.html` -- new include like `date_field.html` for name and email (`type`, `autocomplete`).
- `rentals/templates/rentals/car_card_body.html` / `car_list.html` -- available card's Reserve becomes a link styled as `.button` to its `reserve_url`.
- `rentals/templates/rentals/confirmation.html` -- minimal: heading "Your reservation is saved" (story 8 completes it).
- `rentals/static/rentals/site.css` -- `.summary-rows` (label left, value right, 1px rules), `.page-message`, `.page-message-error`.
- `rentals/tests.py` -- one test per matrix row; the car list's Reserve link points at the form with the dates.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/forms.py`, `rentals/urls.py`, `rentals/views.py` -- form, routes, `reserve`, minimal `confirmation` -- the booking path
- [ ] `rentals/templates/rentals/` -- `reserve.html`, `text_field.html`, minimal `confirmation.html`, Reserve link on the card -- what Anna fills in
- [ ] `rentals/static/rentals/site.css` -- summary rows and page message -- matches DESIGN.md
- [ ] `rentals/tests.py` -- matrix rows -- proves R8, R10 on screen

**Acceptance Criteria:**
- Given a free car, when Anna taps Reserve, fills name and email and taps Reserve, then one reservation is saved with the totals she saw and she lands on the confirmation page.
- Given someone else booked that car meanwhile, when she submits, then she stays on the form with her details, the alert and the link, and nothing is saved.

## Implementation Notes

- Run unattended at Saeed's request ("continue through the remaining stories without asking"); no approval checkpoint. Implemented directly in the parent session.
- Shared helpers in `views.py`: `dates_query` (the two dates as a URL query) and `add_prices` (prices from `pricing`), used by the car list and the booking form.
- The car list's Reserve on an available card is now a link (`a.button`) to the booking form with the dates.
- Checked in the browser at 375px: opened the Corolla form from the list, a bad email showed the error with the name kept, a valid booking (test data, local dev database) landed on the minimal confirmation page; the booked demo Hyundai i20 shows the alert and link.
- `.claude/launch.json` (local, untracked) now runs `runserver` with auto-reload so the preview follows code changes.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 1 medium, 7 low, 0 false, 0 maybe-false. All patched; 62 tests pass.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| A taken car plus a field error showed only the field error, so Anna fixes a form that must fail | medium | patch | POST with an invalid form also checks `overlapping`; new test shows both messages. |
| Conflict on open still showed an enabled Reserve inviting a submit that must fail | low | patch | Reserve is `disabled` whenever the car is taken; details stay visible; test also forces a submit and finds nothing saved. |
| Dates expiring (Istanbul midnight) between open and submit redirected to an empty Search | low | patch | The redirect keeps the query so Search shows the pickup error; new test. Typed name/email are not carried over (the booking can't proceed on those dates anyway). |
| `.page-message-error p` was bold; DESIGN.md `typography.message` is 400 | low | patch | Override removed. |
| `.page-message-success` added though unused (story 8's) | low | patch | Removed; story 8 adds it. |
| Open-form test didn't check empty name and email | low | patch | Asserts both inputs render `value=""`. |
| Unavailable-on-open test didn't check the link or that nothing can be saved | low | patch | Checks the link to the same-dates car list, the disabled Reserve, and a forced submit saving nothing. |
| No test for focus on the alert; email-error focus unchecked; fragile string slice | low | patch | `autofocused_tag` helper: alert has `role="alert"` and `tabindex="-1"`; name or email field focused as appropriate. |

## Design Notes

The session holds only the id of the visitor's own last reservation; the confirmation URL has no id in it, so guessing numbers reveals nothing. This replaces a `/reservations/<id>/` URL, which would have exposed every tourist's name and email (R11).

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass

**Manual checks (if no CLI):**
- Book a car from the car list in the browser at phone width; try an empty name and a bad email; open the Reserve page of the booked demo car.
