---
type: initiative
title: "Tourists can reserve a car in Istanbul with clear TRY and USD prices"
parent: none
sources:
  - _bmad-output/initiative-turkey-car-rental-v1/prd-light-turkey-car-rental/prd-light-turkey-car-rental.md
companions:
  - _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md
  - _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md
risk: medium
---

# Tourists can reserve a car in Istanbul with clear TRY and USD prices

## Description

v1 of an English-language car rental website for foreign tourists in Istanbul, built as a student portfolio project. A tourist picks dates, compares 5 sample cars with prices in TRY and approximate USD, and reserves one without paying; the owner sees every reservation behind a login. It is done when this runs live on PythonAnywhere. Inputs: the final light PRD, and the UX spines that fix how it looks and behaves.

## Outcome

A tourist who doesn't speak Turkish can reserve a car with prices and terms they understand, measured by a friend who has never seen the app reserving a car on the live site in under 2 minutes without help.

## Requirements

- R1 (FR-1): A tourist can choose Istanbul as the city; it is the only city offered.
- R2 (FR-2): A tourist can choose a pickup and a return date; a pickup before today (Istanbul time), or a return on or before the pickup, is rejected with a message, so every rental is at least 1 day.
- R3 (FR-3): All 5 sample cars are always listed for the chosen dates; a car with an overlapping reservation is greyed out, shows "Not available for these dates" in red, and its Reserve button is disabled.
- R4 (FR-4): Each car shows its daily rate and trip total in TRY and USD; the total is the daily rate × the days between pickup and return (Mon→Thu is 3); prices are set in TRY and USD is calculated with the fixed rate and shown in whole dollars, e.g. "≈ $42".
- R5 (FR-5): The owner can change the TRY-to-USD rate in one place; afterwards every USD price shown before booking uses the new rate, and saved reservations keep their stored totals.
- R6 (FR-6): The note "Prices in USD are approximate." appears wherever USD prices are shown.
- R7 (FR-7): Each car shows four one-line terms of sample data: deposit amount, fuel policy, mileage limit, and what's included.
- R8 (FR-8): Reserve on an available car leads to a form for name and email that won't submit without a name and a validly formatted email.
- R9 (FR-9): Submitting the form stores the car, dates, name, email, and the trip total in TRY and USD as shown at booking time, and shows a confirmation page with those details.
- R10 (FR-10): A reservation that overlaps an existing one for the same car is refused with a message and nothing is saved; two bookings overlap when each starts before the other's return date, so a booking may start on another's return day; of two simultaneous submissions, only the first succeeds.
- R11 (FR-11): The owner logs in with a single owner login to see a list of all reservations with car, dates, name, email and totals; nobody else can see it, and tourists never need an account.

## Constraints

- Django 6.1 with server-rendered templates and SQLite (prd Technical approach).
- The TRY-to-USD rate is one setting in `settings.py`; `TIME_ZONE = "Europe/Istanbul"` (prd Technical approach).
- The overlap check and the save run in one database transaction with SQLite `"transaction_mode": "IMMEDIATE"`, testable by submitting two overlapping bookings and expecting exactly one saved (prd Technical approach).
- The owner list is the built-in Django admin (prd Technical approach).
- Hosting is the PythonAnywhere free plan, as the last step after the app works locally; the site must be extended monthly (prd Technical approach).
- English only and light mode only; look and behaviour follow DESIGN.md and EXPERIENCE.md, which win over any mock (prd Non-goals; design; experience).

## Done when

- A friend who has never seen the app reserves a car on the live PythonAnywhere site in under 2 minutes without help.
- Saeed logs in to the admin and sees that booking with its car, dates, name, email and both totals.
- A car booked for overlapping dates shows greyed out with the red message and a disabled Reserve, and a second overlapping booking is refused.
- Prices show correctly in TRY and whole-dollar USD, and changing the rate setting changes new prices but not saved reservations.

## Boundaries

- Out: real payments, tourist accounts or login, cities other than Istanbul, maps, Turkish language, airport pickup, confirmation emails (prd Non-goals).
- Out: a dark theme, loading animations, and any pixel touch beyond the three in DESIGN.md (design Do's and Don'ts).
- Tracer path: Search → Car list → Booking form → Confirmation, then the reservation appears in the owner's admin list.

## References

- prd — _bmad-output/initiative-turkey-car-rental-v1/prd-light-turkey-car-rental/prd-light-turkey-car-rental.md, sections Features and requirements, Technical approach, Non-goals, Success
- design — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md
- experience — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md, sections Information Architecture, State Patterns, Key Flows
- mockup — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/mockups/key-screens-taxi-signal.html

## Notes

- Decision (2026-11-28): deleting a reservation in the admin frees those dates for that car; simple and costs nothing to build (Saeed, answering the prd open question).
- Decision (2026-11-28): scope confirmed by Saeed before slicing.
- Decision (2026-11-28): one epic, epic-booking-site; the app has one outcome and no part is usable alone. Its first story is the platform baseline.
- Decision (2026-11-28): no architecture document and no closing end-to-end suite (Saeed agreed); every story carries its own tests.
- Decision (2026-11-28): real car photos are swapped into the grey slots later, outside the stories.
