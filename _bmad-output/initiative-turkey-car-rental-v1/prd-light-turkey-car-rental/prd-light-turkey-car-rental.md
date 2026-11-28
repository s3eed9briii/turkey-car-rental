---
title: "Turkey Car Rental v1"
template: prd-light
version: 1.1.0
status: final
created: "2026-11-28"
updated: "2026-11-28"
---

# Turkey Car Rental v1

## Table of Contents

- [Vision](#vision): English-language rental site for tourists in Istanbul, portfolio project
- [Users and journeys](#users-and-journeys): tourist finds and reserves a car; owner checks reservations
- [Features and requirements](#features-and-requirements): FR-1–FR-11, search, prices in TRY/USD, terms, reserve, double booking, owner login
- [Non-goals](#non-goals): no payments, tourist accounts, other cities, maps, Turkish, airport pickup, emails
- [Technical approach](#technical-approach): Django 6.1, SQLite, transaction, Django admin, PythonAnywhere
- [Success](#success): friend reserves on the live site in under 2 minutes
- [Open questions](#open-questions): owner cancelling a reservation

## Vision

A simple, English-language car rental website for foreign tourists visiting Istanbul. A tourist picks dates, sees a few cars with clear prices in Turkish lira and US dollars, and reserves one without paying. v1 is a student learning and portfolio project. If it works well, it may grow into a real business.

## Users and journeys

**Tourist:** a foreign visitor who wants a car for a few days, for example to get around Istanbul. They often don't speak Turkish, don't know which rental companies to trust, and find prices and terms confusing.

- **Find and reserve a car:** chooses Istanbul and the pickup and return dates, compares 5 sample cars with prices in TRY and USD, clicks Reserve, enters name and email, and sees a confirmation page with the details.

**Owner (Saeed):** runs the site.

- **Check reservations:** logs in and opens a simple list of all reservations.

## Features and requirements

### Search

- **FR-1** A tourist can choose Istanbul as the city. Result: Istanbul is the only city offered.
- **FR-2** A tourist can choose a pickup date and a return date. Result: a pickup date before today (Istanbul time), or a return date on or before the pickup date, is rejected with a message. A rental is at least 1 day.

### Car list

- **FR-3** A tourist can see the 5 sample cars for the chosen dates. Result: all 5 cars are always listed. A car with an overlapping reservation (FR-10) is greyed out, shows "Not available for these dates" in red, and its Reserve button is disabled.
- **FR-4** A tourist can see each car's daily rate and its total for the whole trip, in both TRY and USD. Result: the total equals the daily rate × the number of rental days, counted as the days between pickup and return (Mon→Thu is 3 days). Prices are set in TRY. USD is calculated with the fixed rate and shown rounded to whole dollars, e.g. "≈ $42".
- **FR-5** The owner can change the TRY-to-USD rate in one place. Result: after a change, every USD price a tourist sees before booking uses the new rate. Saved reservations keep their stored totals (FR-9).
- **FR-6** A tourist sees the note "Prices in USD are approximate." next to the prices. Result: the note appears wherever USD prices are shown.
- **FR-7** A tourist can see four short terms on each car: deposit amount, fuel policy, mileage limit, and what's included. Result: each term is one line of sample data, e.g. "Deposit: 5,000 TRY", "Fuel: full-to-full", "Mileage: unlimited", "Included: basic insurance".

### Reserve

- **FR-8** A tourist can click Reserve on an available car and enter their name and email. Result: the form will not submit without a name and a validly formatted email.
- **FR-9** A tourist who submits the form gets a saved reservation and a confirmation page. Result: the reservation is stored with car, dates, name, email, and the trip total in TRY and in USD as shown at booking time. The confirmation page shows those details.
- **FR-10** A tourist cannot reserve a car for dates that overlap an existing reservation of that car. Two bookings of the same car overlap when each starts before the other's return date; a booking may start on another booking's return day. Result: an overlapping attempt is refused with a message and nothing is saved. If two people submit at the same moment, only the first booking goes through.

### Owner

- **FR-11** The owner can log in with a single owner login and view a list of all reservations. Result: the list shows car, dates, name, email and totals for each reservation, and anyone not logged in as the owner cannot see it. Tourists never need an account.

## Non-goals

- Real payments: v1 records a booking request only.
- Tourist accounts or login. The owner uses a single admin login (FR-11).
- Cities other than Istanbul.
- Maps.
- Turkish language support; v1 is English only.
- Airport pickup.
- Confirmation emails: the confirmation page is enough for v1.

## Technical approach

- **Build and platform:** a website, developed on Windows with Django 6.1 (Python), started with `django-admin startproject`. No starter template: Django provides what's needed.
- **Data:** SQLite, a single file that needs no setup.
  - *Car*: name, daily rate in TRY, deposit, fuel policy, mileage limit, what's included.
  - *Reservation*: car, pickup date, return date, name, email, total in TRY, total in USD.
  - The 5 sample cars are loaded as seed data.
- **Fixed USD rate:** one setting in `settings.py` (FR-5).
- **Time zone:** `TIME_ZONE = "Europe/Istanbul"`, so "today" in FR-2 is Istanbul time.
- **Double booking:** the overlap check and the save run inside one database transaction (`transaction.atomic()`), with SQLite set to `"transaction_mode": "IMMEDIATE"` so a second simultaneous booking waits and then fails the check (FR-10). A test can submit two overlapping bookings and expect exactly one saved.
- **Owner list:** the built-in Django admin with one owner login (FR-11).
- **Hosting:** the PythonAnywhere free plan, which keeps the SQLite file between visits. The site must be extended once a month or it goes offline. Going online is the last step, after the app works locally.
- **Left to the builder:** page styling, URL layout, the sample car data, and the starting USD rate.

## Success

A friend who has never seen the app can reserve a car on the live site in under 2 minutes without help, and Saeed can see the booking in the admin. Unavailable cars appear greyed out with the red message, and prices show correctly in both TRY and USD.

## Open questions

- **Can the owner cancel a reservation in the admin, freeing the car for those dates?** The Django admin allows deleting by default. Answered by Saeed before the build starts. [ASSUMPTION: until then, deleting a reservation frees its dates]
