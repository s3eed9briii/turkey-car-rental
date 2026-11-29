# Reconciliation review: Turkey Car Rental Marketplace PRD

Reviewed: `prd-turkey-car-rental-marketplace.md` (v1.1.0, draft) against `.memlog.md` (later entries win) and the live v1 PRD `prd-light-turkey-car-rental.md`.

**Verdict:** The PRD carries Saeed's decisions, priorities and words faithfully (three sides end to end, approve offices / see all bookings / remove bad listings, browse-book-cancel, add cars-photos-prices-blocked dates-see bookings, no money, instant booking, 24-hour free cancellation, disintermediation deferred, trims, SM-1 fix). One v1 behaviour silently disappears, with real consequences, and a few smaller items are dropped or reframed.

## Gaps

### G-1 (high): Owner cancelling or deleting a booking silently disappears; no one but the tourist can cancel

- **Source:** v1 PRD, Open questions: "Can the owner cancel a reservation in the admin, freeing the car for those dates? ... [ASSUMPTION: until then, deleting a reservation frees its dates]". The live v1 admin allows this.
- **Conflict in new PRD:** Glossary defines Cancellation only as "a tourist ending a confirmed booking through its private cancel link"; FR-15–FR-17 give only the tourist a cancel path; FR-18 and FR-20 are view-only. Change boundary does not say owner deletion is removed. Meanwhile the PRD relies on someone acting on bookings it gives no tool for: FR-16 sends a tourist inside 24 hours to the office (which cannot cancel in the system), and Data and compliance says a suspended office's future bookings "are handled with it and the tourists by the owner". Plain deletion (the v1 behaviour) would also clash with OQ-8 record keeping (possible 3-year duty) and SM-3 counting.
- **Should land:** a new FR under Owner oversight (owner can cancel any booking, status becomes "cancelled", dates freed, tourist and office emailed), with the Glossary "Cancellation" widened; or an explicit line in Change boundary / Decisions that owner deletion is removed, plus an open question for office-side cancellation. Decide whether offices can cancel too (memlog line 11 left office accept/reject undecided before instant booking was chosen).

### G-2 (medium): What happens to v1's live data is not stated

- **Source:** v1 PRD, Technical approach: "The 5 sample cars are loaded as seed data"; FR-9 stores reservations. Memlog line 34 settles "migration" as not applicable.
- **Conflict in new PRD:** Change boundary says "cars belong to offices instead of a fixed seed list" but not whether the 5 sample cars are removed from the live site, and not whether existing v1 reservations (no office, no cancel link) become "confirmed" bookings, are kept read-only, or are deleted. RULE-2 implies office-less cars are hidden, but that is inference, and "Must not change: a confirmed booking's stored totals" suggests old rows are kept.
- **Should land:** one line in Change boundary ("Changes") stating the sample cars are retired at launch and how v1 reservations are kept.

### G-3 (medium): Research duty "no retroactive term changes" is contradicted by FR-6

- **Source:** memlog line 18 (research, lawyer to confirm): platform duties include "no retroactive term changes".
- **Conflict in new PRD:** FR-6 lets an office edit terms; only "stored totals" are protected (FR-6, Must not change). A booked tourist's deposit, fuel policy, mileage limit and inclusions can change after booking. The duty is not in Data and compliance or any open question.
- **Should land:** FR-6 result ("existing bookings keep their stored totals and terms") and the car rental regulation bullet in Data and compliance; or an open question for the lawyer.

### G-4 (low): Disintermediation is reframed as a money question, losing Saeed's framing

- **Source:** memlog line 25: disintermediation is "the hardest problem; Saeed will deal with it later after the app works".
- **In new PRD:** Non-goals and Decisions keep "after the app works", but OQ-1 makes it a money question ("once money is added", "Needed: before any commission or fee", "Blocks: the money release"), and nowhere records that Saeed sees it as the hardest problem.
- **Should land:** OQ-1 wording ("Needed: after the app works, before any commission or fee") and a few words in Non-goals noting it is the hardest open problem.

### G-5 (low): "Dropped" trims recorded as "later version, once offices ask"

- **Source:** memlog line 36: "FR-20 filters dropped, FR-4 password reset dropped (owner resets by hand)"; only FR-19 is "deferred".
- **In new PRD:** MVP scope groups all three under "Trimmed for speed (later version, once offices ask for them)", which promises a revisit Saeed did not state for the two dropped items.
- **Should land:** MVP scope, trimmed list: mark filters and self-service reset as dropped, FR-19 as deferred.

### G-6 (low): Other regulation research details dropped without an open question

- **Source:** memlog line 18: metro offices need >=10 vehicles "(>=5 own)"; cars max 6 model-years and 180,000 km; deposits capped and returned within 7 days; listings must show vehicle details and photos. Memlog line 19: IYS commercial-message rules; cross-border transfer standard contract notified within 5 business days.
- **In new PRD:** Data and compliance keeps only ">= 10 cars" and a general cross-border note. Memlog line 40 says research beyond the compliance summary was set aside deliberately, but the deposit cap bears on FR-5 (office sets any deposit) and the car age/km limits bear on which cars offices may list.
- **Should land:** Data and compliance, car rental regulation bullet (one clause each), or fold into OQ-4 / OQ-12 for the lawyer.

### G-7 (low): v1 owner list columns and form validation not restated

- **Source:** v1 FR-11: list "shows car, dates, name, email and totals for each reservation"; v1 FR-8: form "will not submit without a name and a validly formatted email".
- **In new PRD:** FR-20 says "all bookings ... newest first, and search" without columns (now also needing office and status); FR-11 says "with name and email" without validation. Change boundary "booking rule" may cover FR-8 but is ambiguous (it reads as the overlap rule).
- **Should land:** FR-20 result (columns: car, office, dates, tourist name and email, totals in TRY and USD, status); Change boundary "Stays" naming v1 form validation.

### G-8 (low): v1 tech stack and simultaneous-booking guarantee not named in Change boundary

- **Source:** v1 Technical approach: Django 6.1, SQLite, Django admin, overlap check and save in one IMMEDIATE transaction; v1 FR-10: "If two people submit at the same moment, only the first booking goes through."
- **In new PRD:** Change boundary lists hosting as changing but says nothing on whether Django, SQLite and the Django admin stay (relevant with photo uploads and several office users). RULE-1 "can never" implies the concurrency guarantee but does not restate it for bookings racing blocked-date edits.
- **Should land:** Change boundary "Stays" (stack, admin, simultaneous-submit guarantee), or an explicit note that the stack is left to architecture.

## Checked and consistent

v1 FR-1 (Istanbul only), FR-2 (date rules, Istanbul time), FR-3 (greyed-out unavailable cars, red message), FR-4–FR-6 (TRY/≈USD display, owner's single rate, approximate note), FR-7 (four terms, now office-set), FR-9 (stored totals, confirmation page), FR-10 (overlap rule, extended to blocked dates), v1 Non-goals (payments, tourist accounts, cities, maps, Turkish, airport pickup still out; confirmation emails explicitly changed). Memlog decisions on goal and speed, three sides, Istanbul with 2–3 offices, no payments, instant booking, 24-hour cancellation, cancel link, English office pages, John's detail proposals, SM-1 consistency fix, and OQ-2/3/4/13 status all landed.
