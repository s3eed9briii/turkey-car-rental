# Fresh-reader review: Turkey Car Rental Marketplace PRD (v1.1.0)

Reviewer stance: product owner slicing epics and stories, then developer building from them. I read only the PRD. Money, payments, "going around the platform" and legal content are excluded on purpose and are not raised here.

**Verdict:** You can slice this into epics now. Before stories in onboarding, cancellation and listing management can be built, two critical gaps (pickup time and office user accounts) and a few lifecycle rules need answers.

## Ranked gaps

### 1. The 24-hour cancellation cutoff has no time to measure from (critical)
- **Where:** FR-15, FR-16, RULE-6, UJ-1, Glossary "Booking" ("a pickup and return date").
- **Gap:** A booking has a pickup *date* only. "24 hours before pickup" needs a pickup *time*. Is it 00:00 Istanbul on the pickup date, a fixed office opening hour, or a time the tourist enters?
- **Why it blocks:** FR-15 and FR-16 can't have testable acceptance criteria without it. It also decides whether the booking form and data model need a time field, and how a booking made less than 24 hours before pickup behaves.

### 2. No one creates or manages office user accounts (critical)
- **Where:** FR-1, FR-2, FR-4, Glossary "Office" ("one or more office users").
- **Gap:** The application (FR-1) collects business details but no user, login email or password. FR-2 says "an approved office's users can log in", but no requirement says how those users come to exist. Does approval create one from the application email? Who sets the first password, and how does it reach the office? How does an office get a second user? Can a user be removed?
- **Why it blocks:** The whole office side (FR-4 onward) depends on login. Without this, the onboarding epic has a hole between "approved" and "logged in".

### 3. Future bookings when a car is removed or an office is suspended (high)
- **Where:** FR-3, FR-6, FR-21, Data and compliance ("its future bookings are handled with it and the tourists by the owner"), Change boundary.
- **Gap:** When an office removes a car, the owner removes a listing, or an office is suspended, what happens to that car's or office's *future confirmed* bookings? Do they stay confirmed, get cancelled automatically, or wait for manual handling? Is the tourist emailed? Do the cancel links still work? Can a suspended office's users still log in and see their bookings? FR-3 only says they "cannot add cars". Can a suspension or removal be undone, and can a rejected office apply again?
- **Why it blocks:** These are state-transition rules the developer must code and test. Guessing risks tourists arriving for cars that no longer exist, which is the core trust promise.

### 4. Only the tourist can cancel or change a confirmed booking (high)
- **Where:** FR-15–FR-18, FR-20, Data and compliance (owner "handles" suspended offices' bookings), Non-goals ("Offices accepting or rejecting individual bookings").
- **Gap:** No requirement lets the owner or an office cancel a booking. Examples: the car breaks down, the tourist phones in to cancel, or an office is suspended. FR-20 gives the owner a read-only list. If the owner is meant to handle these bookings, does that happen in the admin (with emails as in FR-17) or entirely outside the system?
- **Why it blocks:** It decides whether the owner-oversight and office-bookings epics include a cancel action and its emails, and it ties into gap 3.

### 5. Hosting, file storage and email service are undecided but shape the build (high)
- **Where:** FR-24, FR-5 (1–5 photos), RULE-10, RULE-11, OQ-11, OQ-13.
- **Gap:** The PRD lists these as open questions, but the architecture depends on them before any story starts. That covers where uploaded photos are stored and served from, whether background or scheduled jobs exist (for retention deletion, RULE-9), and which email service is used. Photo limits (file size, formats) are also not stated.
- **Why it blocks:** The photo upload story (FR-5) and every email story (FR-12, FR-13, FR-17, FR-1, FR-2) need these choices. They are tracked, but they gate the start of the build, not just launch.

### 6. Migration from v1's seed cars and existing bookings is not stated (medium)
- **Where:** Change boundary ("cars belong to offices instead of a fixed seed list").
- **Gap:** What happens to v1's seed cars and any bookings already on the live site? Are they deleted, assigned to an office, or kept as an "owner" office? Is the live data reset at launch?
- **Why it blocks:** The data-model change (car belongs to office) needs a migration story with a defined result, and the live v1 site must not break.

### 7. The cancel link exists only in an email, and the confirmation page is session-only (medium)
- **Where:** Change boundary ("session-only confirmation page" stays), FR-12, FR-14, FR-15, RULE-11.
- **Gap:** If the confirmation email fails or is lost, the tourist has no way to cancel. Should the confirmation page also show the cancel link? Is there a resend path, or does the tourist contact the office or owner (back to gap 4)? What does a booking do when email sending fails? Is it still confirmed, and is the failure logged anywhere?
- **Why it blocks:** It affects the acceptance criteria for FR-11, FR-12 and FR-14 and the error handling in the email stories. SM-4 can't be checked if failures aren't recorded.

### 8. The no-show counter-metric has no way to be recorded (medium)
- **Where:** Success metrics (counter-metrics: "office-reported no-shows").
- **Gap:** Booking status is confirmed or cancelled only. Nothing lets an office report a no-show, so the metric can't be measured from the system. Is it collected informally (for example, by phone to Saeed), or is a status needed?
- **Why it blocks:** It decides whether a booking status or office action belongs in scope. If it's informal, say so, so no one builds it.

### 9. Which address receives office emails, and what the booking lists show (low)
- **Where:** FR-1, FR-13, FR-17, FR-18, FR-20.
- **Gap:** Office emails could go to the business email from the application, to every office user, or both. Also, the columns of the office and owner booking lists aren't stated. Presumably they are car, dates, tourist name and email, total and status, plus the office on the owner's list.
- **Why it blocks:** Minor. A sensible default would work, but stories need one written down.

### 10. A block that overlaps an existing booking, and concurrent bookings (low)
- **Where:** FR-8, RULE-1, SM-3.
- **Gap:** RULE-1 implies that a block overlapping a confirmed booking is refused, and that two tourists booking the same car at the same moment can't both succeed. Neither is stated as a behavior: what message does the office or tourist see?
- **Why it blocks:** It's inferable from RULE-1, but SM-3 makes this a zero-tolerance rule, so the acceptance criteria should state the refusal explicitly.

Nothing else important is missing. The rest (search, pricing and display) leans on v1, and the PRD names those documents explicitly.
