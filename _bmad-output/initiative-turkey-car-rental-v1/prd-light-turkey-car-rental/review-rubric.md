# Rubric review: Turkey Car Rental v1 (light PRD)

Reviewed against `.memlog.md` and the stakes: a hobby or student portfolio project, a light PRD, about 1,250 words. The document was not changed. The empty Table of Contents is intentional and is not flagged.

## Verdict

This is a tight, decision-ready light PRD. Every memlog decision appears in it, there is no theater, and a builder could start Django work from this file alone. Three small gaps remain before it is fully checkable: the overlap rule for back-to-back bookings is not defined, the "no login" non-goal contradicts the owner login, and USD rounding and stored totals are not specified.

## The three fixes that matter most

1. **Define "overlap" (FR-3, FR-10).** Say whether a booking that starts on another booking's return day is allowed. For example: "Reservations overlap when new pickup < existing return and new return > existing pickup; back-to-back bookings (return day = next pickup day) are allowed." This fits the "days between" counting in FR-4.
2. **Fix the login non-goal (Non-goals, line 56).** "User accounts or login" contradicts FR-11's owner login. Change it to "Tourist accounts or login (the owner has a single admin login, FR-11)."
3. **Pin USD display and stored totals (FR-4, FR-5, FR-9).** State the rounding, for example "USD rounded to whole dollars" or "to 2 decimals". Also state whether a saved reservation keeps the USD total from when it was booked, or follows a later rate change. As written, FR-5 ("every USD price on the site reflects the new rate") conflicts with FR-9 storing totals.

## Ratings

| Dimension | Rating |
|---|---|
| 1. Decision-ready | strong |
| 2. Earned | strong |
| 3. Testable | adequate |
| 4. Honest scope | adequate |
| 5. Usable downstream | adequate |

## Findings by dimension

### 1. Decision-ready: strong

The thesis is clear in one line (an English-only, pay-later rental site for Istanbul tourists, and a portfolio project). The decisions in the memlog all show up: dates, 5 cars, TRY and USD with a fixed rate, terms, greyed-out unavailable cars, Django and SQLite, admin login, PythonAnywhere. The hosting trade-off (the monthly extend) is stated.

- **Low**, Technical approach / Hosting (line 73). The PythonAnywhere choice is stated without the rejected alternative. Optional fix: add half a sentence, "chosen over Vercel because SQLite does not persist there" (memlog line 18). This records why, at no scope cost.

### 2. Earned: strong

There are no personas, no boilerplate NFRs and no generic vision. Length fits the stakes (well under the 1,250-word target).

- **Low**, Users and journeys (line 20). The pain "don't know which rental companies to trust" has no requirement behind it. The other two pains are covered by FR-4/6 (prices) and FR-7 (terms). Fix: drop that phrase, or leave it as context. Do not add a feature for it.

### 3. Testable: adequate

Most FRs have a concrete "Result" clause, which is good. These gaps remain:

- **High**, FR-3 (line 37) and FR-10 (line 47). "Overlapping" is not defined, so a test of back-to-back bookings (Mon→Thu, then Thu→Sat) has no expected result. Fix: see top fix 1.
- **Medium**, FR-4 (line 38), FR-5 (line 39) and Success (line 78). USD rounding is not given, so "prices show correctly" cannot be checked exactly. Fix: state the rounding rule and the display format (for example "₺4,500 / $131").
- **Medium**, FR-5 vs FR-9 (lines 39, 46). FR-9 stores totals, but FR-5 says every USD price follows a rate change. It is unclear whether this includes saved reservations and the admin list. Fix: say "totals are stored at booking time; FR-5 applies to prices shown before booking", or say the opposite. Either is one line.
- **Medium**, FR-10 (line 47) and Technical approach / Double booking (line 71). "Only the first of two simultaneous bookings goes through" is asserted, but a plain check-then-save does not guarantee it. Fix: name the mechanism in one clause, for example "the overlap check and the save run in one database transaction (`transaction.atomic`); on the PythonAnywhere free plan's single worker, requests are handled one at a time." No new scope, it just makes the claim true and testable.
- **Low**, FR-2 (line 33). It doesn't say whether "in the past" means before today in Istanbul time, or whether today is allowed as a pickup date. Fix: "pickup may be today or later (Istanbul time)."
- **Low**, FR-7 (line 41). It lists four terms but gives examples for only three, and has no deposit example or currency. Fix: add, for example, "Deposit: ₺5,000".

### 4. Honest scope: adequate

The non-goals are explicit and match memlog line 16, plus the "no confirmation email" decision. All inferences in the memlog (FR-2, FR-4, FR-10) were confirmed by the user and their tags were removed correctly.

- **High**, Non-goals (line 56). "User accounts or login" contradicts FR-11's owner login. Fix: see top fix 2.
- **Low**, Non-goals (line 61). "No confirmation email; ..." starts with "No" in a list of things that are not done, which reads as a double negative. Fix: "Confirmation emails (the confirmation page is enough for v1)."
- **Low**, Open questions (line 82). "None open" is fair for the stakes, but the overlap boundary and USD rounding are real open choices until they are fixed above. Fix: settle them in the FRs, or list them here. Separately, the Django admin lets the owner delete a reservation, which frees those dates. If that behaviour should be stated, put it here as a question, not as a new requirement.

### 5. Usable downstream: adequate

Terms are consistent (Reserve, pickup/return, TRY/USD, owner). FR ids resolve from the Technical approach (FR-5, FR-10, FR-11). The data model covers every field that the FRs display.

- **Medium**, Non-goals vs FR-11. The same contradiction as above. A builder or story slicer could read "no login" literally.
- **Low**, Technical approach / Data (line 68). "totals" does not say whether both TRY and USD are stored. Fix: "total in TRY and total in USD", or "total in TRY (USD derived)", depending on the FR-5/FR-9 decision.
- **Low**, Technical approach / Left to the builder (line 74). The 5 sample cars' names and rates, and the starting USD rate, are not given. Fix: add "sample car data and the starting USD rate" to the builder's list, so their absence reads as delegated rather than forgotten.

## Template "done when" check

- **Every FR can be checked.** Mostly met. FR-3 and FR-10 need the overlap rule, and FR-4 and FR-5 need rounding and the stored-total rule. The rest have explicit Result clauses.
- **The scope edges are explicit.** Mostly met. The non-goals are clear, but the line-56 login wording contradicts FR-11.
- **A builder could start from this file alone.** Yes. The stack, models, seed data, admin and hosting order are all stated, and the gaps above are one-line decisions a builder would otherwise guess.
