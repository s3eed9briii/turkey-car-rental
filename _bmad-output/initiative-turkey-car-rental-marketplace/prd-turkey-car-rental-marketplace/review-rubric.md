# Rubric review: Turkey Car Rental Marketplace PRD

Reviewer: rubric walker (rubric-planning). Document reviewed as of 2026-11-29, weighed against `.memlog.md`. The document was not changed.

## Verdict

This PRD is close to ready for Sofia. Its thesis is clear (three sides end to end in one city, no money), scope is honest, legal items are correctly left as open questions, and nearly every FR can be checked and traces to a journey. Three gaps would force the builder to invent behavior that touches tourists' trust or personal data: how office users get their logins, what happens to confirmed bookings when a car or office goes away, and the missing risks list the initiative altitude asks for.

## Three fixes that matter most

1. **Office user accounts have no origin (high).** FR-2 and FR-4 assume office users can log in, but no FR says who creates the account or sets the first password. The glossary also says an office has "one or more office users", and no capability adds a second one. Fix: in FR-2's result, say that approval creates one office user from the application email with a way to set a password, or that the owner creates users by hand (matching the owner-resets-passwords trim). Then either cut the glossary to "one office user at launch" or add the capability.
2. **Confirmed bookings can be left behind (high).** FR-6 (office removes a car), FR-21 (owner removes a listing) and FR-3 (owner suspends an office) say nothing about confirmed future bookings. A tourist could arrive for a car that no longer exists, and nobody is told. Data and compliance covers this only for the permit deadline. Fix: add a rule that removing or suspending never silently cancels a confirmed booking, and say who tells the tourist and the office (most likely the owner by hand, like the permit case). If that is undecided, add it as an open question.
3. **No risks section (medium, but it feeds the other two).** The template's initiative altitude asks for risks, and the PRD has none. Several real risks are only implied: offices failing to qualify for a permit, going around the platform, fake or no-show bookings (instant booking, no payment, no email check), getting tourists to the site at all (SM-2 needs 30 bookings and no channel is named), relying on one known office, and a solo operator doing every manual step. Fix: add a short Risks list, one line each, pointing to the OQ or rule that answers it. Add no new scope. The word budget allows it if FR-7/RULE-7 and FR-14/FR-12 overlaps are folded together (see below).

## Findings by dimension

### 1. Decision-ready: strong

- **Low**, Decisions: trade-offs are named only for instant booking. Free cancellation's cost (no-shows and fake bookings, with nothing to deter them) is not stated. Fix: add one clause, "accepted risk: no-shows; watched by the counter-metric", so the decision reads as a trade-off.
- **Low**, Data and compliance, "If an office cannot qualify": the owner's operating choice (suspend, handle bookings by hand) is mixed in with research facts. It is properly tagged for the lawyer. Fix: none needed beyond moving the "owner prefers offices that qualify" sentence to Decisions if space allows.

### 2. Earned: strong

- No persona theater, boilerplate NFRs or generic vision. Journeys are short and each one carries a climax and a failure path.
- **Low**, FR-7 vs RULE-7, and FR-12 vs FR-14: each pair says the same thing twice. Fix: keep FR-7 and make RULE-7 a pointer, or drop RULE-7. This frees words for the Risks list without going over the ceiling.

### 3. Testable: adequate

- **High**, FR-2 / FR-4: account creation is not specified (fix 1 above).
- **Medium**, FR-24: one FR with four results (domain plus HTTPS, hosting that stays up, daily backups, email). Its result is "see RULE-10–RULE-12", which is a pointer, not a checkable result, and "reliable email sending" is a vague adjective. Fix: keep FR-24 as the custom domain over HTTPS on paid hosting, and let RULE-10 and RULE-11 carry backups and email.
- **Medium**, RULE-11: "do not land in spam for common providers" cannot be checked as written. Fix: name the providers (for example Gmail and Outlook) and the check (a test send to each lands in the inbox).
- **Medium**, SM-4: "every booking email delivered" has no measure. Fix: say how it is measured, for example "the email service's log shows no failed or bounced sends for booking emails", and treat a failure as an incident.
- **Low**, counter-metrics: "office-reported no-shows" and "office complaints about wrong availability" have no threshold, while cancellation rate has one (under 30%). Fix: give each a threshold or a review trigger, for example "more than 2 in a month triggers a review".
- **Low**, FR-3: it is unclear whether a suspended office's users can still log in and see their bookings, which they need in order to serve tourists already booked. Fix: say so in the result.
- **Low**, FR-9 / FR-10: "greyed out" and "v1's card" are screen details below initiative altitude. Fix: state the result ("shown as unavailable"; "shows office name") and leave the screen to UX.

### 4. Honest scope: strong, with gaps

- Non-goals are explicit, and money and going around the platform are deferred with OQ-1. The trimmed items (FR-19, filters, self-service reset) are recorded. Legal items are left open, not set as defaults. All of this matches the memlog.
- **High**, FR-3 / FR-6 / FR-21: what happens to bookings that are left behind (fix 2 above).
- **Medium**, missing Risks section (fix 3 above).
- **Medium**, RULE-5 / FR-6: a booking keeps its stored totals, but not the terms shown at booking (deposit, fuel policy, mileage limit, what's included). An office could edit terms after a tourist booked. The memlog's research also lists "no retroactive term changes" as a platform duty. Fix: extend RULE-5 so a booking keeps the terms shown when it was made. If Saeed sees this as a legal item, add it to OQ-9 instead.
- **Medium**, launch gate: OQ-5–OQ-11 each say "before launch", but MVP scope never says launch waits on them, and OQ-7 and OQ-10 have no "Blocks" line. For a founder who wants speed, the gate should be stated once. Fix: add one line to MVP scope, "Launch is blocked until OQ-5–OQ-11 and OQ-13 are answered", and add "Blocks: launch" to OQ-7 and OQ-10.
- **Medium**, offices cannot cancel: Non-goals says offices don't accept or reject bookings, but there is no path when an office's car breaks down before a booked pickup. Fix: do not add scope. Add an open question ("How does an office that cannot honour a booking tell the tourist: through the owner by hand, or later a capability?").
- **Low**, OQ-14 vs Non-goals: messaging between tourists and offices is a non-goal, yet OQ-14 asks whether offices should message tourists. Fix: label OQ-14 "for a later version" so it does not read as reopening MVP scope.
- **Low**, what offices need from the tourist (phone, licence, age) and listing fields the regulation may want (model year, km): these are scope ideas, not gaps. The memlog set them aside on purpose. Fix: if they are kept at all, add them to OQ-9 or OQ-12 as questions.

### 5. Usable downstream: adequate

- IDs resolve, the gap at FR-19 is explained in MVP scope, and terms match the glossary.
- **Medium**, RULE-12 covers office URLs only. The tourist's private cancel link opens a booking that holds personal data. Fix: extend RULE-12 so a cancel link cannot be guessed and shows only its own booking.
- **Low**, UJ-2 "Realized by FR-1–FR-8, FR-18" leaves out FR-13, the office booking email that is UJ-2's climax. Fix: add FR-13.
- **Low**, length: about 3,040 words including front matter, right at the ceiling of about 3,000. Fix: any additions (Risks, booking-left-behind rule) should be paid for by merging the duplicate pairs from dimension 2.

## Template done-when check

| Done-when line | Result |
|---|---|
| Every FR checkable at its altitude | Mostly. FR-24 is a bundle with a pointer result; FR-2/FR-4 leave account creation open. |
| Every FR traces to a journey or need | Yes. FR-22–FR-24 trace to owner needs and quality rules, not journey beats, which is acceptable. UJ-2's list misses FR-13. |
| Every journey beat that needs the product has an FR | Mostly. UJ-2's "once approved, he logs in" has no FR for creating the login. |
| Non-goals and out-of-scope explicit | Yes. |
| Success metrics name counter-metrics (above hobby stakes) | Yes. Two of the three have no threshold. |
| Shape fits the product | Yes. Three sides, rules and compliance fit a small public marketplace. No Risks section, which the initiative altitude asks for. |
| Nothing invented to fill a section | Yes. Every section traces to a memlog decision or to research. Areas that don't apply were left out, not padded. |
| Ceiling about 3,000 words | At the ceiling; additions need offsetting cuts. |
