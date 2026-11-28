---
status: final
created: "2026-11-28"
updated: "2026-11-28"
sources:
  - ../prd-light-turkey-car-rental/prd-light-turkey-car-rental.md
---

# Turkey Car Rental v1 — Experience Spine

Visual reference: [`mockups/key-screens-taxi-signal.html`](mockups/key-screens-taxi-signal.html). This spine wins on any conflict with that mock or any other mock.

## Foundation

Responsive web. Phone is primary (tourists book from their phone); laptop is supported. Built as Django server-rendered templates: every page arrives complete from the server, so there is no client-side loading state. No UI kit. `DESIGN.md` is the visual reference; this spine is the behaviour. English only (`lang="en"`). Light mode only.

## Information Architecture

| Surface | Reached from | Purpose | PRD |
|---|---|---|---|
| Search | Site root; wordmark; Change dates | Choose Istanbul and pickup/return dates | FR-1, FR-2 |
| Car list | Search submit | All 5 cars for the dates, prices, terms, Reserve | FR-3, FR-4, FR-6, FR-7 |
| Booking form | Reserve on an available car | Enter name and email, submit (own page) | FR-8, FR-10 |
| Confirmation | Booking form submit (success) | Saved booking details and reassurance | FR-9 |
| Owner reservation list | Django admin (`/admin/`) | All reservations, owner only | FR-11 |

Linear path: Search → Car list → Booking form → Confirmation. No step labels ("Step N of 3" dropped by decision). No navigation menu. [ASSUMPTION: the wordmark links to Search on every tourist page.] [ASSUMPTION: the owner list keeps the Django admin's default look; it is not themed with Taxi Signal.]

→ Composition reference: `mockups/key-screens-taxi-signal.html` (Search, Car list, Confirmation; Car list on laptop). The Booking form is spine-only.

## Voice and Tone

Microcopy. Brand voice lives in `DESIGN.md` Brand & Style. Errors are simple and friendly: say what to do, no codes, no blame.

| Surface | Accepted copy (verbatim) |
|---|---|
| Search heading | "Find a car for your trip" |
| City hint | "Istanbul is our only city for now." |
| Search button | "Search cars" |
| How it works | "Pick your dates, choose a car, and reserve. No payment is needed to reserve." |
| Car list | "Prices in USD are approximate." (FR-6) · "Available" · "Not available for these dates" (FR-3) · "Reserve" |
| Confirmation heading | "Your reservation is saved" |
| Confirmation lead | "Here are the details of your booking request." |
| Confirmation message | "No payment needed now. We've saved your booking request." |
| Email error | "Please enter a valid email" |
| Just-booked conflict | "These dates aren't available" + link "See other cars for these dates" |

Not yet in the log, smallest defaults in the same voice:

- [ASSUMPTION: Booking form heading "Reserve {car name}".]
- [ASSUMPTION: Booking form submit label "Reserve".]
- [ASSUMPTION: Missing name: "Please enter your name".]
- [ASSUMPTION: Pickup before today: "Please pick a pickup date from today onwards".]
- [ASSUMPTION: Return on or before pickup: "Please pick a return date after the pickup date".]
- "Change dates" appears in the laptop mock only. [ASSUMPTION: the same control also appears on phone, under the date summary.]

Formats from the mock: dates "Fri 4 Dec", range "Fri 4 Dec → Sun 6 Dec", rate "1,450 TRY / day", USD "≈ $42" (whole dollars, FR-4), total "2,900 TRY · ≈ $85".

## Component Patterns

Behavioural. Visual specs live in `DESIGN.md` Components.

| Component | Use | Behavioural rules |
|---|---|---|
| Header `{components.header}` | Every tourist page | Static. Pixel car mark `{components.pixel-car-mark}` is decorative (`aria-hidden`). Wordmark links to Search (see IA assumption). |
| Date field `{components.date-field}` | Search | Pickup and return. [ASSUMPTION: native `<input type="date">` so the phone's own date picker opens; value displayed back as "Fri 4 Dec" on later pages.] Validated on submit (FR-2). [ASSUMPTION: pre-filled with the chosen dates when returning via Change dates.] |
| City select `{components.city-select}` | Search | Single option, Istanbul, preselected (FR-1). Hint below. |
| Text input `{components.text-input}` | Booking form | Name and email. Keeps the typed value after a failed submit. Email uses `type="email"` for the phone keyboard. |
| Primary button `{components.button-primary}` | Search, car card, Booking form | Submits or goes forward. One per form; one per available card. |
| Disabled button `{components.button-disabled}` | Unavailable car card | Real `disabled` attribute; not focusable, does nothing (FR-3). |
| Tag `{components.tag}` | Date summary | Shows the rental length in days (FR-4 counting). Not interactive. |
| Date summary `{components.date-summary}` | Car list | Shows the chosen dates. Change dates `{components.change-dates-link}` returns to Search with the dates kept. |
| Car card `{components.car-card}` | Car list | All 5 cars always listed (FR-3). Reserve opens the Booking form for that car and those dates. |
| Car card unavailable `{components.car-card-unavailable}` | Car list | Shown when the car has an overlapping reservation (FR-10 rule). Prices and terms still readable; Reserve disabled; red text below. |
| Photo slot `{components.photo-slot}` | Car card, Confirmation | Not interactive. See Media: car photos. |
| Price block `{components.price-block}` | Car card | Daily rate and trip total, TRY and USD (FR-4); USD from the current fixed rate (FR-5). |
| Terms list `{components.terms-list}` | Car card | Four lines: Deposit, Fuel, Mileage, Included (FR-7). Always visible, no expand. |
| USD note `{components.usd-note}` | Car list, Booking form, Confirmation | Present wherever a USD price is shown (FR-6). [ASSUMPTION: the mock omits it on Confirmation; it is added there and on the Booking form summary.] |
| Status dot `{components.status-dot}` | Available car card | Static. The word "Available" carries the meaning; the dot is `aria-hidden`. |
| Inline field error `{components.field-error}` | Search, Booking form | Under the failing field after submit; [ASSUMPTION: linked to its field with `aria-describedby`.] |
| Page message `{components.page-message-error}` / `{components.page-message-success}` | Booking form (error), Confirmation (success) | Error variant for the just-booked conflict (FR-10), at the top of the form, with the link "See other cars for these dates". Success variant closes the Confirmation details. |
| Confirmation details `{components.confirmation-details}` | Confirmation | Rows: Car, Pickup, Return, Total (from the mock) [ASSUMPTION: plus Name and Email rows, since FR-9 says the page shows them and the mock omits them]. Totals are the stored ones (FR-9). |
| Checkmark stamp `{components.checkmark-stamp}` | Confirmation | Plays once on page load. Never loops, no replay control. Decorative (`aria-hidden`); the heading says it. |

## State Patterns

| Surface | State | Treatment |
|---|---|---|
| Search | Default | City preselected; date fields [ASSUMPTION: empty on first visit]. "Search cars". |
| Search | Invalid dates (FR-2) | Page re-renders with the dates kept; inline field error under the failing date, red border. |
| Car list | Default | Date summary, days tag, USD note, 5 cards. |
| Car list | Car unavailable (FR-3) | That card in `{components.car-card-unavailable}`; others unchanged. [ASSUMPTION: if all 5 are unavailable, all 5 are greyed and no extra message is shown.] |
| Car list | No dates / bad dates in URL | [ASSUMPTION: redirect to Search; with bad dates, Search shows the FR-2 errors.] |
| Booking form | Default | [ASSUMPTION: short summary of car, dates and total (TRY, ≈ USD, USD note) above Name and Email; reuses the confirmation-details rows.] |
| Booking form | Validation errors (FR-8) | Re-render with values kept; inline errors: "Please enter your name" (Voice and Tone assumption), "Please enter a valid email". Nothing saved. |
| Booking form | Just booked by someone else (FR-10) | Anna stays on the form. Error page message "These dates aren't available" with link "See other cars for these dates" (Car list, same dates, where that car is now greyed). [ASSUMPTION: name and email stay filled in.] Nothing saved. |
| Booking form | Reached for an unavailable car or without dates | [ASSUMPTION: same as the conflict state when dates are present; otherwise redirect to Search.] |
| Confirmation | Success (FR-9) | Stamp, "Your reservation is saved", lead, small photo, details, success page message. [ASSUMPTION: reached by redirect after the save, so reloading shows the same page and never books twice.] |
| Owner list | Not logged in | Django admin login page (FR-11). |
| Owner list | Empty / default | Django admin's own empty and list states. |
| All | Focus | `{components.focus-ring}` on every focusable element. |
| All | Loading | None. Server-rendered pages; no loading animation (decision). |

## Interaction Primitives

- Tap or click to act. Every step is a plain link or a form submit (full page load). [ASSUMPTION: no JavaScript is required for the flow.]
- Validation happens on submit, server-side, through Django forms. [ASSUMPTION: forms use `novalidate` so the friendly copy is shown instead of browser bubbles.]
- Back button works at every step; Change dates is the in-page route back.
- Motion: only the checkmark stamp, once. Status dot and car mark are static.
- **Banned:** step labels, loading animations, blinking or looping motion, modals, carousels, payment fields, account sign-up.

## Accessibility Floor

Behavioural. Visual contrast lives in `DESIGN.md` Colors.

- WCAG AA [ASSUMPTION: WCAG 2.2 AA as the version].
- Reduced motion (`prefers-reduced-motion: reduce`): the stamp shows its final frame, no animation.
- Alt text: real car photos use "{Car name}, {colour}, front three-quarter view" (e.g. "Toyota Corolla, white, front three-quarter view"). [ASSUMPTION: grey placeholder slots show no car, so they use `alt=""` until real photos arrive.] Pixel mark, status dot and stamp are `aria-hidden`.
- Status never by colour alone: "Available" and "Not available for these dates" are real text. Unavailable cards carry an accessible name such as "Hyundai i20, not available for these dates" (from the mock).
- Keyboard: Tab order follows reading order; every control reachable and operable; disabled Reserve is skipped. Focus ring `{components.focus-ring}` on `:focus-visible`.
- Every field has a visible `<label>`. [ASSUMPTION: on an error re-render, focus moves to the first error or the error page message, and the page message uses `role="alert"`.]
- Touch targets [ASSUMPTION: at least 44 × 44px]. Buttons and inputs meet this at their mock sizes; the Change dates control needs extra padding on phone to reach it.
- Inputs use 16px text so phones don't zoom on focus.

## Key Flows

### Flow 1 — Find and reserve a car (Anna from Germany, a weekend in Istanbul, on her phone)

1. Anna opens the site on her phone. Search shows "Find a car for your trip", Istanbul already selected with "Istanbul is our only city for now."
2. She picks pickup Fri 4 Dec and return Sun 6 Dec and taps "Search cars".
3. The Car list shows "Fri 4 Dec → Sun 6 Dec", a "2 days" tag and "Prices in USD are approximate."
4. She scrolls the 5 cards: photo, "Available", daily rate and total in TRY with "≈ $" amounts, and the four terms. One car is greyed with "Not available for these dates".
5. She checks the deposit and mileage on the Toyota Corolla and taps "Reserve".
6. The Booking form shows her car, dates and total. She enters her name and email and taps "Reserve".
7. **Climax:** the Confirmation page. The pixel checkmark stamps in once beside "Your reservation is saved". Below: "Here are the details of your booking request.", the car photo, car, pickup, return, her name and email, and "2,900 TRY · ≈ $85". The last line, "No payment needed now. We've saved your booking request.", tells her she is done and owes nothing yet.

**Failure path (FR-10, just booked):** at step 6 another tourist reserves the same car for overlapping dates a moment earlier. Anna stays on the form, her name and email still filled in, with "These dates aren't available". She taps "See other cars for these dates", lands on the Car list for the same dates with that car greyed out, and reserves another.

**Failure path (FR-2, FR-8):** a return date before pickup, or a mistyped email, re-renders the page with the friendly inline error under the field and her other entries kept.

### Flow 2 — Check reservations (Saeed, the owner, on his laptop)

1. Saeed opens `/admin/` and logs in with the single owner login.
2. He opens Reservations.
3. **Climax:** Anna's booking is in the list with car, dates, name, email and both totals (FR-11). He knows the site works.

Failure: anyone not logged in as the owner sees only the admin login page. Cancelling follows the PRD's open question (deleting a reservation frees its dates, per the PRD assumption).

## Responsive & Platform

| Viewport | Behaviour |
|---|---|
| Phone (primary) | Single column, `{spacing.gutter-phone}` gutters. Cards stacked. Pickup and return side by side. Days tag at the right of the date summary; Change dates below it (Voice and Tone assumption). |
| Laptop | Per the mock: content centred at `{spacing.content-max-laptop}`, `{spacing.gutter-laptop}` gutters; cards side by side (auto-fit, min `{spacing.card-min-laptop}`); days tag inline after the dates; Change dates at the right. |

[ASSUMPTION: the switch happens at 768px.] [ASSUMPTION: Search, Booking form and Confirmation, not mocked on laptop, stay a single centred column about 480px wide.] Works in current phone and desktop browsers; no app.

## Media: car photos

- One photo per car on the Car list card and on the Confirmation page (decision). Realistic and clear, not cartoonish.
- **Now:** grey placeholder slots `{components.photo-slot}` (16:9; small 160px slot `{components.photo-slot-small}` on Confirmation). [ASSUMPTION: the mock's "Sample photo slot" tag and caption are review annotations and are not built.]
- **Later:** Saeed swaps in real photos from free stock (Unsplash or Pexels), all from the same front three-quarter angle on a similar plain light background, cropped with `object-fit: cover`. [ASSUMPTION: Saeed checks each photo's licence when he picks it.]
- Unavailable cards show the photo in greyscale at 0.55 opacity.
- Alt text pattern in Accessibility Floor. The renderer's car colours (Clio red, i20 silver) and sample cars are placeholders; sample car data is left to the builder (PRD).
