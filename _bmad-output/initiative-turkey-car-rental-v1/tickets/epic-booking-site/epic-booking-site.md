---
type: epic
title: "Tourists reserve a car on the live site"
parent: initiative-turkey-car-rental-v1
covers: [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11]
sources:
  - _bmad-output/initiative-turkey-car-rental-v1/initiative-turkey-car-rental-v1.md
companions:
  - _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md
  - _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md
after: []
risk: high
status: done
---

# Tourists reserve a car on the live site

## Description

The whole v1 booking site as one epic: a tourist searches Istanbul by dates, compares the 5 cars with TRY and USD prices, reserves one, and the owner sees it in the admin, running live on PythonAnywhere. It is one epic because the app has one outcome and no part is usable on its own.

## Outcome

A tourist can reserve a car on the live site with prices and terms they understand, and the owner sees every booking.

## Requirements

- R1 (parent R1): A tourist can choose Istanbul as the city; it is the only city offered.
- R2 (parent R2): A tourist can choose a pickup and a return date; a pickup before today (Istanbul time), or a return on or before the pickup, is rejected with a message, so every rental is at least 1 day.
- R3 (parent R3): All 5 sample cars are always listed for the chosen dates; a car with an overlapping reservation is greyed out, shows "Not available for these dates" in red, and its Reserve button is disabled.
- R4 (parent R4): Each car shows its daily rate and trip total in TRY and USD; the total is the daily rate × the days between pickup and return (Mon→Thu is 3); prices are set in TRY and USD is calculated with the fixed rate and shown in whole dollars, e.g. "≈ $42".
- R5 (parent R5): The owner can change the TRY-to-USD rate in one place; afterwards every USD price shown before booking uses the new rate, and saved reservations keep their stored totals.
- R6 (parent R6): The note "Prices in USD are approximate." appears wherever USD prices are shown.
- R7 (parent R7): Each car shows four one-line terms of sample data: deposit amount, fuel policy, mileage limit, and what's included.
- R8 (parent R8): Reserve on an available car leads to a form for name and email that won't submit without a name and a validly formatted email.
- R9 (parent R9): Submitting the form stores the car, dates, name, email, and the trip total in TRY and USD as shown at booking time, and shows a confirmation page with those details.
- R10 (parent R10): A reservation that overlaps an existing one for the same car is refused with a message and nothing is saved; two bookings overlap when each starts before the other's return date, so a booking may start on another's return day; of two simultaneous submissions, only the first succeeds.
- R11 (parent R11): The owner logs in with a single owner login to see a list of all reservations with car, dates, name, email and totals; nobody else can see it, and tourists never need an account.

## Constraints

All of the initiative's Constraints bind this epic: Django 6.1, SQLite, the rate setting, Istanbul time, the one-transaction overlap check, the Django admin, PythonAnywhere last, English and light mode only, and the UX spines.

## Done when

- A friend who has never seen the app reserves a car on the live PythonAnywhere site in under 2 minutes without help.
- The owner sees that booking in the live admin with every field and both totals.
- An overlapping booking is refused and the booked car shows greyed with the red message.
- All story tests pass, and the full Search to Confirmation flow works on a phone and a laptop.

## Boundaries

- Out: everything in the initiative's Boundaries; real car photos (grey slots only).
- Must not change: a saved reservation's stored totals.

## References

- parent — _bmad-output/initiative-turkey-car-rental-v1/initiative-turkey-car-rental-v1.md, section Requirements
- design — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md
- experience — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md
- mockup — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/mockups/key-screens-taxi-signal.html

## Notes

- Decision (2026-11-28): the tracer bullet is story 1, a Django project listing the 5 sample cars; story 2, the overlap rule, comes next as the least certain part.
- Decision (2026-11-28): the refactor sweep (10) waits on every story except going live (11), so hosting stays the last step as Saeed asked.
- Decision (2026-11-28): no architecture document; the prd's Technical approach settles it.
- Decision (2026-11-28): no closing end-to-end suite; every story carries its own tests.
- Decision (2026-11-28): real photos are swapped into the grey slots later, outside these stories.
- Decision (2026-11-28): Saeed moved story 3 (base design) ahead of story 2 to see the design early; story 2 still comes before any screen that books (5, 7).
- Decision (2026-11-28): refined from the initiative's lines alone; the PRD and UX spines settle what the stories need.
- Decision (2026-11-28): epic closed as done, confirmed by Saeed. Closure check against Done when: (1) a friend who had never seen the app booked on the live site https://saeedsabri.pythonanywhere.com without help — Saeed confirmed "it works perfectly fine"; (2) owner sees bookings in the live admin — confirmed by Saeed with that test; live admin login page and HTTPS verified in the browser; (3) overlap refused and booked car greyed — proven by the test suite and local browser checks, not separately exercised on the live site; (4) all 78 tests pass and the Search-to-Confirmation flow was checked at phone and laptop width. R1–R11 each covered by a built story; no work dropped.
