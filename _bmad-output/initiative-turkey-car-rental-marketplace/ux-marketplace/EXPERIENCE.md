---
status: final
created: "2026-11-29"
updated: "2026-11-29"
sources:
  - ../initiative-turkey-car-rental-marketplace.md
  - ../architecture-marketplace/architecture-marketplace.md
  - ../../initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md
---

# Turkey Car Rental Marketplace — Experience

Visual identity: [DESIGN.md](DESIGN.md). Tourist behaviour, copy and accessibility not restated here are inherited from v1's EXPERIENCE.md; this file wins where they differ.

## Foundation

Responsive web, Django server-rendered pages, no UI kit, English only. Tourists: phone first. Offices: laptop first, every page usable on a phone. Owner: default Django admin, not restyled.

## Information Architecture

| Side | Page | Address | Requirements |
| --- | --- | --- | --- |
| Tourist | Search, car list, booking form, confirmation (v1, restyled) | `/`, `/cars/`, `/cars/<id>/reserve/`, `/reservation/confirmed/` | R9–R14 |
| Tourist | Cancel booking | `/booking/<token>/` | R15–R17 |
| Tourist | Privacy, terms, contact | `/privacy/`, `/terms/`, `/contact/` | R23 |
| Office | Apply | `/office/apply/` | R1 |
| Office | Log in, set password | `/office/login/`, `/office/set-password/…` | R2, R4 |
| Office | Home: upcoming bookings, then cars | `/office/` | R18 |
| Office | Cars list, add, edit (details, photos, remove), blocked dates | `/office/cars/…` | R5–R8 |
| Office | All bookings | `/office/bookings/` | R18 |
| Owner | Offices, cars, reservations, failed emails | `/admin/` | R2, R3, R19–R22 |

Footer on every tourist and office page links Privacy, Terms, Contact.

## Voice and Tone

Short, plain, friendly; say what to do. New copy (v1 copy kept):

| Where | Copy |
| --- | --- |
| Apply | "List your cars" · "We check every office before it goes live." · Done: "Thanks. We'll email you when your office is approved." |
| Set password | "Choose your password" |
| Office home | "Upcoming bookings" · empty: "No bookings yet." · "Your cars" |
| Add car | "Add a car" · "Save car" · "Add photos (1–5)" |
| Remove car | "Remove this car" · refused: "This car has future bookings. Contact us to remove it." |
| Block dates | "Block dates" · "First day" · "Last day" · refused: "These dates have a booking." |
| Suspended office | "Your office is paused. You can see your bookings; contact us to reactivate." |
| Cancel page | "Cancel your booking" · "Cancel booking" · done: "Your booking is cancelled." · too late: "Online cancellation ended. Please call the office: [phone]." |
| Price changed | "The price changed; please check it again." |
| Car card | "[Office name] · Permit [number]" |

[ASSUMPTION: office-side copy above is drafted; Saeed may change wording.]

## Component Patterns

- **Header:** office pages show "Office" and Log out; tourist pages unchanged.
- **Office bookings table:** columns car, pickup, return, tourist name, email, total, status; upcoming first; phone: each row becomes a card.
- **Office cars list:** photo thumbnail, name, daily price, status; "Add a car" primary button.
- **Car form:** one column; photos added after the car is saved (AD-11); each photo can be removed or moved first.
- **Block dates:** first day and last day inputs; list of blocks with "Remove".
- **Remove car:** secondary button, then a confirm page.
- **Cancel page:** booking summary (snapshot), one primary "Cancel booking" button, then a confirm step.

## State Patterns

| Page | States |
| --- | --- |
| Apply | default · field errors · submitted |
| Office login | default · wrong details · not approved yet ("Your office is not approved yet.") |
| Office home | bookings · empty · suspended (read-only banner) |
| Car form | new · editing · photo too big or wrong type ("Use a JPG, PNG or WebP under 5 MB.") · removed (read-only) |
| Block dates | default · overlap refused |
| Cancel page | can cancel · already cancelled · too late |
| Booking form | as v1 · price changed |

## Interaction Primitives

Plain links and form posts; no JavaScript needed. Every destructive action (remove car, remove block, cancel booking) has a confirm step. After every save, a success message at the top of the next page.

## Accessibility Floor

Inherits v1: WCAG AA, labels on every field, errors linked to fields, focus on first error, 44px touch targets, reduced motion respected. Tables have header cells; on phone, cards keep the same labels. Photos have alt text "[car name], photo [n]".

## Key Flows

**Mehmet adds a car (laptop).**
1. Opens the approval email, sets his password.
2. Logs in, lands on "Upcoming bookings" (empty) and "Your cars".
3. Taps "Add a car", fills details, saves.
4. Adds 3 photos.
5. Blocks Fri 11 – Sun 13 Dec for service.
6. **Climax:** a booking email arrives; the booking shows on his home page.

**Anna cancels (phone).**
1. Opens the cancel link in her email.
2. Sees her booking and "Cancel booking"; confirms.
3. **Climax:** "Your booking is cancelled." and an email.
Failure: on the pickup day, the page shows the office's phone instead.

**Saeed approves an office (admin).**
1. Email: new office applied. Opens Offices in the admin.
2. Checks details and permit, runs "Approve".
3. **Climax:** Mehmet gets his set-password email.

## Responsive & Platform

Phone: single column, tables become cards. Laptop: office pages use the full 1080px width; tourist pages as v1.

## Restyle of v1 tourist pages

One story: replace Taxi Signal tokens in `site.css` with DESIGN.md tokens, swap the pixel car mark for the line icon, load Space Grotesk and Inter, update the design test. Layout and behaviour unchanged.
