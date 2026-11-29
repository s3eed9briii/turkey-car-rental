---
title: "Turkey Car Rental Marketplace"
template: prd
version: 1.1.0
status: final
created: "2026-11-29"
updated: "2026-11-29"
---

# Turkey Car Rental Marketplace

## Table of Contents

- [Document purpose](#document-purpose): readers, inputs (v1 PRD, v1 UX)
- [Vision](#vision): three-sided marketplace for owner, tourists and rental offices
- [Users and journeys](#users-and-journeys): UJ-1 tourist books and cancels, UJ-2 office lists cars, UJ-3 owner approves and oversees
- [Glossary](#glossary): owner, office, office user, tourist, car, blocked dates, booking, cancellation
- [Features and requirements](#features-and-requirements): FR-1–FR-25, onboarding, listings, availability, booking, cancellation, office bookings, owner oversight, trust pages, launch readiness
- [Rules](#rules): RULE-1–RULE-8, RULE-13, no double booking, own data only, bookings never cancelled silently
- [Non-goals](#non-goals): money, going around the platform (for now), accounts, reviews
- [MVP scope](#mvp-scope): in, launch gate, out, trimmed, risks
- [Success metrics](#success-metrics): SM-1–SM-4, counter-metrics
- [Quality and constraints](#quality-and-constraints): RULE-9–RULE-12, privacy, reliability, email, security
- [Change boundary](#change-boundary): what stays from v1, what changes
- [Experience and platform](#experience-and-platform): web, Taxi Signal, office language
- [Data and compliance](#data-and-compliance): KVKK, GDPR, e-commerce, 2027 rental regulation
- [Decisions](#decisions): instant booking, cancellation, logins, owner cancels, terms kept
- [Open questions](#open-questions): OQ-1–OQ-16

## Document purpose

This PRD defines the first market version of Turkey Car Rental: a marketplace where Saeed (the owner) runs the site, foreign tourists book cars, and Istanbul rental offices list their own cars. Sofia turns it into Requirements and epics for the builder. It builds on v1, live at https://saeedsabri.pythonanywhere.com, and does not repeat it:

- v1 PRD: `_bmad-output/initiative-turkey-car-rental-v1/prd-light-turkey-car-rental/prd-light-turkey-car-rental.md` (search, car list, TRY and ≈ USD prices, booking, confirmation, owner admin).
- v1 UX: `_bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md` and `EXPERIENCE.md` (Taxi Signal design, tourist screens).

Legal points come from desk research on 29 Nov 2026 and are not legal advice; each is an open question for a lawyer or accountant.

## Vision

Foreign tourists in Istanbul want a car for a few days, but they don't speak Turkish, don't know which offices to trust, and find prices and terms confusing. Small local offices have cars but little reach to foreign tourists. Turkey Car Rental puts both on one simple English site: tourists compare real cars from approved offices with clear prices in Turkish lira and US dollars, book instantly without paying online, and can cancel for free; offices manage their own cars, prices and free dates and see every booking; Saeed approves who sells and keeps the marketplace clean.

The first launch proves the three sides work end to end in one city with 2–3 offices, as soon as the app works; money, more cities and more languages come later.

## Users and journeys

**Tourist:** a foreign visitor renting for a few days. Needs clear prices, a trustworthy office, and a booking they can rely on or cancel.

**Office:** a small Istanbul rental business. Needs foreign customers without extra work, control over which cars are offered when, and every booking in one place.

**Owner:** Saeed, running the platform alone. Needs to decide who sells, see everything, and remove anything bad quickly.

**UJ-1. Anna books a car, then changes her mind.** Anna, from Germany for a long weekend, opens the site on her phone. She searches her dates, compares cars from two offices, each showing the office, price in TRY and ≈ USD and terms, and reserves one with her name and email. *Climax:* the confirmation page and an email say the booking is saved, with the office's name, address and phone. When her plans change, she cancels through the private link in the email and gets a cancellation email. *Failure:* on the day before pickup or later, the link explains she can no longer cancel online and shows the office's contact. Realized by FR-9–FR-17.

**UJ-2. Mehmet puts his cars on the site.** Mehmet, who runs a small office, applies with his business details and rental permit number. Once Saeed approves him, he gets an email to set his password, logs in, adds three cars with photos, daily prices and terms, and blocks the dates one car is in service. *Climax:* a tourist books; Mehmet gets an email and sees it in his bookings list. Realized by FR-1–FR-8, FR-13, FR-18.

**UJ-3. Saeed keeps the marketplace clean.** Saeed is emailed that a new office applied, checks its details and permit number, and approves it. Later he removes a misleading listing in one step. *Climax:* he opens one list of all bookings across all offices and sees what is happening. Realized by FR-1–FR-3, FR-20–FR-22, FR-25.

## Glossary

- **Owner:** Saeed, the platform operator; one person with full access.
- **Office:** a rental business that lists cars. Has one office user at launch, many cars, and a status: applied, approved, rejected or suspended.
- **Office user:** the person who logs in for one office and acts only for it.
- **Tourist:** a person who books; has no account.
- **Car:** one vehicle an office offers, with photos, a daily price in TRY, terms, and a status: active or removed. Belongs to exactly one office.
- **Blocked dates:** a date range an office marks a car unavailable, for reasons other than a booking.
- **Booking:** one tourist's reservation of one car from a pickup date to a return date, with the totals and terms shown when it was made. Status: confirmed or cancelled.
- **Cancellation:** ending a confirmed booking, by the tourist through the private cancel link or by the owner.

## Features and requirements

Ordered by dependency; each feature is a likely epic. A listing is what tourists see for one car: its details, price, terms and office.

### Office onboarding

- **FR-1** An office can apply with business name, address, phone, email and rental permit number. Result: the application is stored as "applied" and the owner is emailed.
- **FR-2** The owner can approve or reject an applied office. Result: approval creates the office's one office user from the application email and emails a link to set the password; rejection emails the office and allows no login.
- **FR-3** The owner can suspend an approved office. Result: its listings leave the tourist site at once and its user cannot add cars; its confirmed bookings stay valid and visible (RULE-13).
- **FR-4** An office user can log in and out with their email and password. Result: they reach only their own office's pages; a forgotten password is reset by the owner.

### Office car listings

- **FR-5** An office user can add a car with name, transmission, seats, daily price in TRY, deposit, fuel policy, mileage limit, what's included, and 1–5 photos. Result: the car is listed under that office.
- **FR-6** An office user can edit a car's details, price and photos, or remove a car that has no future confirmed bookings. Result: changes show on the tourist site; bookings keep their stored totals and terms; a car with future bookings cannot be removed and the office is told to ask the owner.
- **FR-7** Every listing shows its office's name and permit number. Result: a tourist sees who supplies each car before booking.

### Availability

- **FR-8** An office user can block and unblock date ranges for one of their cars. Result: the car shows as unavailable for any overlapping search and cannot be booked for it.

### Tourist search and booking

- **FR-9** A tourist can search Istanbul by pickup and return dates and see every active car of every approved office. Result: as in v1, across all offices, unavailable cars greyed out.
- **FR-10** A tourist can see each car's photos, price in TRY and ≈ USD, terms and office. Result: v1's card with real photos and the office line.
- **FR-11** A tourist can book an available car instantly with name and email. Result: the booking is confirmed at once with totals and terms stored, and the car is unavailable for those dates.
- **FR-12** A tourist gets a confirmation email when they book. Result: it holds the car, office name, address and phone, dates, total and a private cancel link.
- **FR-13** The office gets an email for each new booking of its cars. Result: it holds the car, dates, total and the tourist's name and email.
- **FR-14** The confirmation page shows the office's name, address and phone. Result: the tourist knows where to collect the car.

### Cancellation

- **FR-15** A tourist can cancel a confirmed booking through its private cancel link until the end of the day before pickup (Istanbul time). Result: the booking becomes "cancelled" and the dates are free again.
- **FR-16** From the day before pickup onwards, the cancel link refuses and shows the office's contact details. Result: nothing changes.
- **FR-17** Every cancellation emails the tourist and the office. Result: both know the car is free.

### Office bookings

- **FR-18** An office user can see their cars' bookings, upcoming first, with status. Result: no other office's bookings appear.

### Owner oversight

- **FR-20** The owner can see all bookings across all offices in one list, newest first, and search by tourist name or email. Result: one list for the whole marketplace.
- **FR-21** The owner can remove any listing. Result: it leaves the tourist site at once, its confirmed bookings stay valid (RULE-13), and the office is emailed the reason.
- **FR-22** The owner can see all offices with their status and permit number. Result: one list to manage who sells.
- **FR-25** The owner can cancel any confirmed booking. Result: it becomes "cancelled", the dates are free, and the tourist and office are emailed (FR-17). Offices cannot cancel bookings; they contact the owner.

### Trust pages

- **FR-23** Tourists and offices can read a privacy notice, terms of use and a contact page, linked from every page; tourists see the privacy notice before booking. Result: the pages exist; their content comes from OQ-6–OQ-9.

### Launch readiness

- **FR-24** The site runs on its own domain over HTTPS, on hosting that does not switch off without warning, with daily backups and reliable email. Result: the domain loads over HTTPS and RULE-10 and RULE-11 hold on the live site.

## Rules

- **RULE-1** A car never has two confirmed bookings, or a booking and a blocked range, that overlap; back-to-back is allowed, and of two simultaneous bookings only the first goes through.
- **RULE-2** Only active cars of approved offices are visible to tourists or bookable.
- **RULE-3** An office user sees and changes only their own office's cars, blocked dates and bookings.
- **RULE-4** A tourist's personal data is shown only to the office they booked and to the owner.
- **RULE-5** Offices set prices in TRY; USD is approximate, from the owner's single rate; a booking keeps the totals and terms shown when it was made.
- **RULE-6** All dates and the cancellation limit use Istanbul time.
- **RULE-7** Every listing names its office and permit number.
- **RULE-8** The site takes no money: no payment, deposit, commission or fee passes through it; tourists pay the office at pickup.
- **RULE-13** A confirmed booking is never cancelled silently: removing a car or listing or suspending an office leaves it valid; only the tourist (FR-15) or the owner (FR-25) cancels, and both sides are emailed.

## Non-goals

- **Money, for now:** online payments or deposits, commission, fees, invoices (RULE-8).
- **Stopping tourists and offices from going around the platform, for now:** Saeed will deal with it after the app works (OQ-1). No requirement here hides contact details or restricts contact for that reason.
- Tourist accounts, reviews and ratings, messaging between tourists and offices.
- Cities beyond Istanbul, Turkish for tourists, maps, airport pickup, native apps.
- Offices accepting, rejecting or cancelling individual bookings.

## MVP scope

**In:** FR-1–FR-18 and FR-20–FR-25 for Istanbul with 2–3 approved offices. Before launch, v1's 5 sample cars and test bookings are removed and real offices' cars replace them.

**Launch gate:** the site opens to the public only when OQ-5–OQ-11 and OQ-13 are answered.

**Out:** everything in Non-goals. Turkish for tourists and more cities come in a later version, once launch shows demand; money after OQ-1 and a registered business (OQ-10).

**Trimmed for speed** (a later version, once offices ask):

- **FR-19** An office user can see a calendar of one car's bookings and blocked dates. The list in FR-18 is enough to start.
- Filters on the owner's booking list (FR-20) and self-service password reset (FR-4).

**Risks** (watched, not solved, here):

- Offices may not get a rental permit or reach 10 cars by mid-2027 (OQ-4, OQ-12).
- Tourists and offices may deal directly and skip the platform (OQ-1).
- Instant booking with no payment invites no-shows and fake bookings (OQ-15).
- Launch depends on one known office and one person running the platform.
- There is no plan yet for bringing tourists to the site (OQ-16).

## Success metrics

Targets set for now; revisit after the first month live (OQ-2).

- **SM-1** 2–3 approved offices, each with at least 5 cars listed, within 1 month of launch. Validates FR-1–FR-8. Cars listed on the site are separate from the fleet of at least 10 an Istanbul office needs for its permit from 1 Jul 2027.
- **SM-2** At least 30 confirmed bookings in the first 3 months. Validates FR-9–FR-14.
- **SM-3** Zero double bookings or bookings on blocked dates. Validates RULE-1.
- **SM-4** Every booking and cancellation email delivered to tourist and office. Validates FR-12, FR-13, FR-17.
- **Counter-metrics:** cancellation rate under 30% (balances SM-2); office-reported no-shows (balances SM-2, OQ-15); office complaints about wrong availability (balances SM-1).

## Quality and constraints

- **RULE-9** Privacy: tourist data is kept only as long as OQ-8 sets, then deleted; passwords are stored hashed; every page is HTTPS.
- **RULE-10** Reliability: the live site needs no monthly manual extend; the database is backed up daily, and a restore is tested once before launch.
- **RULE-11** Email: booking, cancellation and approval emails arrive within 5 minutes and pass the email service's spam checks.
- **RULE-12** Security: office and owner pages require login; an office user cannot reach another office's data by changing a URL; a cancel link is unguessable and opens only its own booking.

## Change boundary

**Stays:** the Django app; v1 search, date rules, Taxi Signal design, price display, overlap rule and session-only confirmation page. Database and hosting are decided in architecture (OQ-11).
**Changes:** cars belong to offices instead of a seed list; the owner admin gains office approval, listing removal and booking cancellation; the free PythonAnywhere plan is replaced (FR-24).
**Added:** office side, blocked dates, emails, cancellation, trust pages.
**Must not change:** a confirmed booking's stored totals and terms; no double bookings.

## Experience and platform

Responsive web, phone first for tourists, laptop likely for offices. The tourist side keeps v1's Taxi Signal look and English copy. Office pages are in English for the first offices; Turkish follows if they need it (OQ-3). Office and owner screens need UX work (`bmad-ux`) before build.

## Data and compliance

Personal data: tourists' names and emails; office users' names, emails and passwords; offices' business details. Each point is from desk research and needs a lawyer or accountant:

- **KVKK:** a privacy notice at collection; sharing booking data with the office likely rests on the contract; separate consent for marketing email (and the İYS register); defined retention; VERBİS registration likely exempt at this size; hosting outside Turkey is a cross-border transfer needing a standard contract (notified within 5 business days) or adequacy (OQ-5, OQ-6, OQ-8, OQ-11).
- **GDPR:** applies if the site targets people in the EU; then a GDPR-grade notice, rights and breach handling, host terms, and possibly an EU representative (OQ-7).
- **E-commerce:** ETBİS registration before starting as an intermediary; pre-booking information and 3-year transaction records may apply even without payment (OQ-9, OQ-10).
- **Car rental regulation (from 1 Jan 2027):** offices need a per-branch permit and, in Istanbul, at least 10 cars (5 in their own name), cars at most 6 model-years and 180,000 km, deposits capped and returned within 7 days; platforms must check permits and show permit numbers (from 1 Jan 2028). FR-1 and FR-7 prepare for this.
- **If an office cannot qualify:** it can be listed until its permit deadline (1 Jul 2027 for offices already operating, unless extended); without a permit by then it is suspended (FR-3) and the owner resolves its future bookings with the office and tourists (FR-25). The owner prefers offices that have, or are getting, a permit and 10+ cars (OQ-4, OQ-12). Dates to be confirmed by a lawyer.

## Decisions

- Instant booking over office confirmation: faster for tourists and matches v1.
- Free cancellation until the end of the day before pickup; no pickup times are needed.
- No money in this PRD; tourists pay the office at pickup.
- Tourists cancel by a private email link instead of accounts.
- Approval creates one office user who sets a password from an emailed link.
- Bookings are never cancelled silently; only the tourist or the owner cancels.
- A booking keeps the terms it was made with, like its price.
- Going around the platform is deferred until the app works (OQ-1).

## Open questions

- **OQ-1** How will the platform stop tourists and offices going around it and dealing directly? Saeed calls this the hardest problem and will deal with it after the app works. Owner: Saeed. Needed: before any commission or fee.
- **OQ-2** Are the SM-1–SM-4 targets right? Set from John's proposal. Owner: Saeed. Needed: after the first month live.
- **OQ-3** Must office pages be in Turkish for the first offices? Owner: Saeed, after asking his office. Needed: before office UX. Blocks: office copy.
- **OQ-4** Does the office Saeed knows have, or plan, a permit and at least 10 cars? Owner: Saeed. Needed: before onboarding. Blocks: SM-1.
- **OQ-5** Are the platform and each office separate data controllers, and is a data-sharing agreement needed? Owner: lawyer. Needed: launch gate. Blocks: FR-23.
- **OQ-6** What must the privacy notice say under KVKK and, if it applies, GDPR? Owner: lawyer. Needed: launch gate. Blocks: FR-23.
- **OQ-7** Does GDPR apply, and is an EU representative needed? Owner: lawyer. Needed: launch gate. Blocks: FR-23.
- **OQ-8** How long are tourist and booking records kept, including any 3-year e-commerce duty? Owner: lawyer. Needed: launch gate. Blocks: RULE-9.
- **OQ-9** What must the terms of use and pre-booking information include? Owner: lawyer. Needed: launch gate. Blocks: FR-23.
- **OQ-10** Does launching with no fees still require a registered business and ETBİS registration? Owner: lawyer and accountant. Needed: launch gate.
- **OQ-11** Where is the site hosted, and what does a transfer of data outside Turkey require? Owner: Saeed with a lawyer. Needed: launch gate. Blocks: FR-24.
- **OQ-12** Should the platform check permit numbers against the Ministry system before 2028? Owner: Saeed. Needed: before onboarding.
- **OQ-13** Which email service and which domain name? Owner: Saeed. Needed: launch gate. Blocks: FR-12, FR-24.
- **OQ-14** For a later version: should offices message tourists through the site? For now they only see the email. Owner: Saeed.
- **OQ-15** How do offices report no-shows and fake bookings, and what does the owner do? Owner: Saeed. Needed: after the first month. Blocks: the no-show counter-metric.
- **OQ-16** How will tourists find the site (search, social media, hotels, the offices)? Owner: Saeed. Needed: before launch. Blocks: SM-2.
