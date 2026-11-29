---
type: initiative
title: "Tourists book cars from approved Istanbul rental offices, end to end"
parent: none
sources:
  - _bmad-output/initiative-turkey-car-rental-marketplace/prd-turkey-car-rental-marketplace/prd-turkey-car-rental-marketplace.md
companions:
  - _bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/DESIGN.md
  - _bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/EXPERIENCE.md
  - _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md
  - _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md
  - _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md
risk: high
---

# Tourists book cars from approved Istanbul rental offices, end to end

## Description

Turns the live v1 site into a three-sided marketplace: Saeed approves rental offices and oversees every booking; offices list their own cars, prices and blocked dates and see their bookings; tourists book any office's car instantly, get emails, and can cancel for free. No money moves through the site. It is done when the three sides work end to end on reliable hosting with a real domain, ready to open once the legal questions are answered. Input: the final marketplace PRD; it builds on the finished v1 initiative.

## Outcome

Tourists can book real cars from 2–3 approved Istanbul offices on one trustworthy site, and offices get bookings without extra work, measured by 2–3 offices with 5+ cars listed in the first month and 30 confirmed bookings in the first 3 months.

## Requirements

- R1 (FR-1): An office can apply with business name, address, phone, email and rental permit number; the application is stored as "applied" and the owner is emailed.
- R2 (FR-2): The owner can approve or reject an applied office; approval creates the office's one office user from the application email and emails a set-password link; rejection emails the office and allows no login.
- R3 (FR-3): The owner can suspend an approved office; its listings leave the tourist site at once, its user cannot add cars, and its confirmed bookings stay valid and visible.
- R4 (FR-4): An office user can log in and out with email and password and reaches only their own office's pages; the owner resets forgotten passwords.
- R5 (FR-5): An office user can add a car with name, transmission, seats, daily price in TRY, deposit, fuel policy, mileage limit, what's included and 1–5 photos; it is listed under that office.
- R6 (FR-6): An office user can edit a car's details, price and photos, or remove a car with no future confirmed bookings; bookings keep their stored totals and terms; a car with future bookings cannot be removed.
- R7 (FR-7): Every listing shows its office's name and permit number.
- R8 (FR-8): An office user can block and unblock date ranges for their cars; a blocked car shows unavailable and cannot be booked for overlapping dates.
- R9 (FR-9): A tourist can search Istanbul by dates and see every active car of every approved office, unavailable ones greyed out.
- R10 (FR-10): A tourist can see each car's photos, price in TRY and ≈ USD, terms and office.
- R11 (FR-11): A tourist can book an available car instantly with name and email; the booking is confirmed with totals and terms stored and the car becomes unavailable for those dates.
- R12 (FR-12): The tourist gets a confirmation email with car, office name, address and phone, dates, total and a private cancel link.
- R13 (FR-13): The office gets an email for each new booking with car, dates, total and the tourist's name and email.
- R14 (FR-14): The confirmation page shows the office's name, address and phone.
- R15 (FR-15): A tourist can cancel through the private cancel link until the end of the day before pickup (Istanbul time); the booking becomes "cancelled" and the dates are free.
- R16 (FR-16): On the pickup day or later, the cancel link refuses and shows the office's contact; nothing changes.
- R17 (FR-17): Every cancellation emails the tourist and the office.
- R18 (FR-18): An office user can see their cars' bookings, upcoming first, with status, and no other office's.
- R19 (FR-20): The owner can see all bookings across offices in one list, newest first, and search by tourist name or email.
- R20 (FR-21): The owner can remove any listing; it leaves the tourist site at once, its confirmed bookings stay valid, and the office is emailed the reason.
- R21 (FR-22): The owner can see all offices with their status and permit number.
- R22 (FR-25): The owner can cancel any confirmed booking; the dates are freed and tourist and office are emailed; offices cannot cancel bookings.
- R23 (FR-23): Tourists and offices can read a privacy notice, terms of use and a contact page linked from every page; tourists see the privacy notice before booking.
- R24 (FR-24): The site runs on its own domain over HTTPS, on hosting that does not switch off without warning, with daily backups and reliable email.

## Constraints

- No two confirmed bookings, or a booking and a blocked range, may overlap for one car; back-to-back is allowed; of two simultaneous bookings only the first goes through (RULE-1).
- Only active cars of approved offices are visible or bookable (RULE-2).
- An office user sees and changes only their own office's cars, blocked dates and bookings; a URL change cannot reach another office's data (RULE-3, RULE-12).
- A tourist's personal data is shown only to the booked office and the owner (RULE-4).
- Offices price in TRY; USD is approximate from the owner's single rate; a booking keeps the totals and terms shown when it was made (RULE-5).
- Dates and the cancellation limit use Istanbul time (RULE-6).
- Every listing names its office and permit number (RULE-7).
- No money passes through the site; tourists pay the office at pickup (RULE-8).
- Tourist data is kept only as long as OQ-8 sets; passwords are hashed; every page is HTTPS (RULE-9).
- No monthly manual extend; daily backups with one tested restore before launch (RULE-10).
- Booking, cancellation and approval emails arrive within 5 minutes and pass the email service's spam checks (RULE-11).
- Office and owner pages require login; a cancel link is unguessable and opens only its own booking (RULE-12).
- A confirmed booking is never cancelled silently; only the tourist or the owner cancels, and both sides are emailed (RULE-13).
- The Django app, v1 search, date rules, Taxi Signal design, price display and session-only confirmation stay; v1's sample cars and test bookings are removed before launch (prd Change boundary, MVP scope).
- The site opens to the public only when OQ-5–OQ-11 and OQ-13 are answered (prd MVP scope, launch gate).

## Done when

- 2–3 approved offices each list at least 5 cars on the live site within a month of launch.
- A tourist books a car from an office, both receive emails within 5 minutes, and the tourist cancels through the link before the cut-off.
- The owner approves an office, removes a listing and cancels a booking, and no confirmed booking is ever lost silently.
- No double bookings or bookings on blocked dates occur.
- The site runs on its own domain over HTTPS on reliable hosting with daily backups, and the launch-gate questions are answered.

## Boundaries

- Out: money (payments, deposits, commission, fees), stopping tourists and offices going around the platform (for now, OQ-1), tourist accounts, reviews, messaging, cities beyond Istanbul, Turkish for tourists, maps, airport pickup, native apps, offices accepting, rejecting or cancelling bookings (prd Non-goals).
- Out for now: an office calendar view (FR-19), owner list filters, self-service password reset (prd MVP scope, trimmed).
- Tracer path: an office applies, the owner approves, the office adds a car, a tourist books it, both get emails, and the owner sees the booking.

## References

- prd — _bmad-output/initiative-turkey-car-rental-marketplace/prd-turkey-car-rental-marketplace/prd-turkey-car-rental-marketplace.md, sections Features and requirements, Rules, Quality and constraints, MVP scope, Data and compliance, Open questions
- design — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md (tourist side)
- experience — _bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md (tourist side)
- architecture — _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md (AD-1 to AD-14)
- previous initiative — _bmad-output/initiative-turkey-car-rental-v1/initiative-turkey-car-rental-v1.md

## Notes

- Parked: FR-19 (office calendar view), deferred by Saeed for speed.
- Open question: office pages in English or Turkish (prd OQ-3); Saeed asks his office; blocks office-side copy.
- Open question: hosting and database (prd OQ-11) and email service and domain (prd OQ-13); Saeed decides, with a lawyer on data transfer; blocks R12, R13, R24.
- Open question: legal launch gate (prd OQ-5–OQ-10); lawyer and accountant; blocks the public launch, not the build.
- Open question: going around the platform (prd OQ-1), no-shows (prd OQ-15), tourist acquisition (prd OQ-16); Saeed, after the app works.
- Decision (2026-11-29): five epics in build order, one capability each (offices join, offices list cars, tourists book across offices, bookings under control, ready for launch); the first epic's first stories carry the platform baseline. Approved by Saeed.
- Decision (2026-11-29): run bmad-architecture before planning stories (office logins and permissions, email sending, photo storage, database and hosting are shared by several epics), then a bmad-ux pass for the office and owner screens. Approved by Saeed.
- Decision (Saeed, 2026-11-29): no approval step. An office signs up with its details and a password and can list cars at once; the owner is emailed about each new office and pauses (suspends) one if needed. Replaces the approve/reject part of R1 and R2; the sign-up page sets the password, and the owner's set-password link stays for forgotten passwords.
