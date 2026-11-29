---
type: review
lens: reconcile
target: _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md
against: _bmad-output/initiative-turkey-car-rental-marketplace/initiative-turkey-car-rental-marketplace.md
date: '2026-11-29'
---

# Reconcile review: architecture spine vs. marketplace initiative

**Verdict:** The spine gives a home to nearly every requirement and gets the hard ones right (overlap, locking, scoping, snapshots, tokens, no deletes, offices cannot cancel). Seven gaps remain. Three are contradictions, and four leave a requirement with no rule.

## Gaps

### High

**G1. Tourist cancel cut-off: AD-9 sides with R16 against R15 without saying so.**
R15 says a tourist can cancel "until the end of the day before pickup (Istanbul time)". R16 says the link refuses "from the day before pickup". The ticket contradicts itself on the day before pickup. AD-9 ("allowed while today in Istanbul is before the day before pickup") quietly takes R16's reading, so on the day before pickup R15 allows the cancel and AD-9 refuses it. Istanbul time itself has a home (`TIME_ZONE = 'Europe/Istanbul'`, `timezone.localdate()`). The open question is which day is the last one. The spine should state the chosen boundary and send the conflict back to the ticket owner, not settle it silently inside a rule.

**G2. A failed email is lost silently. That breaks RULE-13, RULE-11 and the Done-when.**
AD-10 says "a sending failure is logged and never undoes the booking", and Deferred puts off any queue or retry. RULE-13 says "both sides are emailed" on every cancellation. Done-when says "no confirmed booking is ever lost silently", and RULE-11 sets the 5-minute arrival. Under the spine, one failed synchronous SMTP call means the office never hears of a booking (R13) or a cancellation (R17), and only a server log knows. Nothing records that the email was not sent, and nothing makes the failure visible to the owner. Keeping the booking is correct. What has no home is the guarantee that the email still goes out within 5 minutes.

### Medium

**G3. Office removing a car with future bookings: the refusal has no rule.**
R6 says a car with future confirmed bookings cannot be removed by the office. The spine only says that removing a car "never touches reservations" (AD-3). It names no service and no check that refuses the office's removal, and the car-removal path is not among the AD-1/AD-6 services. The owner's removal (R20) does go through with bookings kept, so the two paths behave differently. As written, an office view could set `status=removed` on a car that still has bookings.

**G4. Removal reason emailed to the office (R20) has nowhere to live.**
AD-6 routes "remove listing" through `offices.remove_listing` and AD-10 binds R20. But the Car model conventions give `removed_by` and no reason field. A plain Django admin action also has no step where the owner types a reason. "The office is emailed the reason" has no stored field, no input and no template named.

**G5. A suspended office cannot see its confirmed bookings, which R3 requires.**
R3 says a suspended office's "confirmed bookings stay valid and visible". AD-4's `@office_required` needs the office to be approved, so a suspended office user is locked out of every `/office/` page, the bookings list (R18) included. R3 only stops the office adding cars. The spine blocks the whole office side instead. Either the decorator needs a suspended mode, or the spine must state that "visible" means visible to the owner and tourist only.

**G6. Spam checks (RULE-11) and HTTPS on the own domain (R24, RULE-9) are not covered.**
RULE-11 needs emails to "pass the email service's spam checks". The spine picks Brevo SMTP but says nothing about authenticating the sending domain, so the requirement has no home. R24 needs "its own domain over HTTPS". AD-12 covers hosting and backups. The custom domain, and its certificate on PythonAnywhere, appear only as a word in the map row. The existing DEPLOY.md forces HTTPS for the `pythonanywhere.com` subdomain only.

**G7. Daily backups leave out the photos.**
RULE-10 and R24 ask for daily backups with a tested restore. AD-12 backs up the database (`mysqldump`) only. The office-uploaded photos under `MEDIA_ROOT` (AD-11) are not backed up, so a restore brings back cars without their 1–5 required photos (R5).

### Low

**G8. Launch gate and v1 test-data removal have no home.**
The constraint "opens to the public only when OQ-5–OQ-11 and OQ-13 are answered" has no architectural or deploy-step home. Neither the spine nor its Deferred list mentions it. AD-13 removes v1 sample cars and their reservations. It does not remove test bookings made on live office cars before launch ("test bookings are removed before launch"). AD-13 deleting reservations also sits against AD-3 "Reservations are never deleted", with no stated exception.

**G9. The spine fixes Brevo and the EU host before OQ-11 and OQ-13 are answered.**
The ticket Notes say hosting, database, email service and domain are open questions that wait on a lawyer's data-transfer answer. The spine adopts PythonAnywhere EU and Brevo as decided. Deferred notes a fallback for hosting but none for Brevo.

**G10. Data retention (RULE-9, OQ-8) has no home.**
"Tourist data is kept only as long as OQ-8 sets." The spine has no hook for it, not even a Deferred entry pending OQ-8.

**G11. Small rules the spine never writes down.**
- Permit number on each listing (R7, RULE-7): the map row names it, but no rule says every tourist listing shows the office name and permit, or that `listed()` carries them.
- Hashed passwords (RULE-9): Django auth gives this by default, but the spine never says so.
- Trust pages (R23): the map points to "Conventions", but no convention covers the trust pages, the links from every page, or showing the privacy notice before booking.
- R1 needs the owner emailed on each application, but the spine never says where the owner's address comes from.
- R4: the owner resets forgotten passwords, which has no named path.
- AD-5 reuses Django's password-reset token views. Nothing stops the self-service reset form going live, and that form is out of scope.
- The apply and login pages under `/office/` must skip `@office_required`. AD-4 says every `/office/` view is wrapped.

## Landed cleanly (checked)

- Unguessable link that opens only its own booking: AD-9.
- Terms kept: AD-8.
- Offices cannot cancel: AD-3 and AD-6 allow only `by=TOURIST|OWNER`.
- No double booking or simultaneous booking: AD-1 and AD-2.
- Office scoping: AD-4.
- Only listed cars are visible or bookable: AD-7.
- Reservations never deleted in the admin: AD-3.
- No monthly manual extend: paid PythonAnywhere plan, AD-12.
