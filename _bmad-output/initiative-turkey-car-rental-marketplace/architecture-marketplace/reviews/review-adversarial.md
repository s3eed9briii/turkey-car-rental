---
type: review
lens: adversarial (incompatible-pair construction)
target: _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md
against: initiative-turkey-car-rental-marketplace.md, tickets/tickets.toml (epics 1-5), rentals/ (v1 code)
date: '2026-11-29'
verdict: 'Not yet a safe build substrate: 7 high, 8 medium, 3 low holes'
---

# Adversarial review: incompatible pairs

Method: for each pair, two units (stories or epics) are built independently. Each obeys every AD as written. They still ship something incompatible. Every pair ends with the AD change that closes the hole. The spine is not edited here.

**Verdict:** the spine handles the dangerous centre well. It has one writer for availability (AD-1), one overlap query (AD-2), no deletes (AD-3), office scoping (AD-4) and emails sent after commit (AD-10). The holes are at the edges it does not name:
- **status transitions.** There is no transition table for Office, Car or Reservation, and no rule that a change must happen exactly once.
- **who owns `Car.status`.** Nothing assigns it to a service.
- **the boundary between what a user types and what is stored.** This covers inclusive and exclusive dates, the email used as login, and the cancel deadline.
- **migration order across epics.**

None of these needs a new paradigm. Most need one more sentence in an existing AD.

## Summary

| # | Pair | Clash | Severity | Fix lands in |
|---|---|---|---|---|
| 1 | Tourist cancel (E4) x Owner cancel action (E4) | Double cancel: emails sent twice, `cancelled_by` overwritten | high | AD-3 / AD-1 |
| 2 | Confirmation email + page (E3) x Cancel link (E4) | Email promises a cancel day the link refuses (R15 vs R16) | high | AD-9 |
| 3 | Block form (E2) x Overlap check / tourist search (E2/E3) | Office's last blocked day is bookable | high | AD-2 + Dates convention |
| 4 | Office removes car (E2) x Tourist books (E3) / Owner removes listing (E4) | Two writers of `Car.status`, unlocked, so a removed car keeps a future booking | high | new AD (car lifecycle service) |
| 5 | Approve office creates user (E1) x Office login (E1) | User created with username A, login expects email B, so no one can log in | high | AD-5 |
| 6 | Suspend office (E1) x Reinstate / re-approve (E1/E4) | No transition table: reinstating calls `approve_office` and creates a second user | high | new AD (status transitions) |
| 7 | Add `cancel_token`/snapshot/status (E3) x Purge v1 sample data (E5) | Unique-token migration fails on live v1 rows; the purge runs two epics too late | high | AD-13 |
| 8 | `@office_required` (E1) x Office bookings list (E4) | Suspended office locked out, but R3 says its bookings stay visible | medium | AD-4 |
| 9 | Office remove-car rule (E2) x Bookings list "upcoming" (E4) | Two definitions of "future booking"; a car on rent today can be removed | medium | AD-2 |
| 10 | New-booking/cancel emails (E3/E4) x AD-8 snapshot | Office email address is not in the snapshot, so AD-8 forbids the only source | medium | AD-8 / AD-10 |
| 11 | Car price edit (E2) x Reserve form (E3) | Tourist sees price P1 and is booked at P2 | medium | AD-8 |
| 12 | `approve_office` set-password mail (E1) x AD-10 notifications | Django's reset form sends its own mail, synchronously, outside `notifications.py` | medium | AD-5 / AD-10 |
| 13 | Add car with photos (E2) x `photos.save_photo` (E2) | `upload_to="cars/<car id>/"` before the car has an id gives `cars/None/` | medium | AD-11 |
| 14 | Office car edit (E2) x Owner remove listing (E4) | Office edits or re-lists a car the owner removed | medium | AD-4 / new lifecycle AD |
| 15 | Owner edits Office in admin (E1) x Office login (E1) | `Office.email` and `User` email/username drift apart | medium | AD-5 / AD-6 |
| 16 | Booking service tests (SQLite) x Production (MySQL) | `select_for_update` is a no-op on SQLite; a missing lock passes every test | medium | AD-1 / AD-12 / Tests |
| 17 | Suspend office (E1) x `create_reservation` (E3) | Suspension takes no car lock, so a booking can land after suspension commits | low | AD-1 |
| 18 | Notification tests (E3) x Service tests (E4) | `on_commit` never fires in `TestCase`, so email tests pass vacuously or are skipped | low | Tests convention |

---

## 1. Double cancellation: emails twice, `cancelled_by` overwritten. Severity: high

- **Unit A:** E4 "tourist cancels via link". The view loads the reservation by token and checks `status == confirmed` and `can_tourist_cancel`. It calls `booking.cancel_reservation(r, by=TOURIST)`.
- **Unit B:** E4 "owner cancels booking". This is an admin action over a queryset. It calls `booking.cancel_reservation(r, by=OWNER)` for each selected row.
- **Both obey the ADs:** both go through `cancel_reservation` (AD-1, AD-3, AD-6). The service locks the car row, sets `status`, `cancelled_by` and `cancelled_at`, and queues emails on commit (AD-10).
- **The clash:** AD-1 locks the *car* row. No AD says the service must re-read the *reservation* under that lock and refuse if it is already cancelled. Three cases break:
  - The tourist double-clicks, opens two tabs, or cancels while the owner cancels.
  - The owner selects a row that is already cancelled.
  In each case `cancel_reservation` runs twice. Both sides get two cancellation emails. The second run sets `cancelled_by=OWNER` over the tourist's cancellation, which breaks the audit of who cancelled. A refresh after the redirect does the same. The same gap applies to `approve_office` (two set-password emails) and `remove_listing` (two "removed" emails).
- **AD fix (tighten AD-3, add to AD-1):** "Every status-changing service locks the row it changes, re-reads it inside the transaction, and acts only if the current status allows the transition. Otherwise it raises `ValueError` (user copy) and sends nothing. Emails are queued only on an actual transition. A second call is a refusal, never a second email." Add a test convention: "every transition service has a 'called twice, one email' test."

## 2. Cancel cut-off: the email promises a day the link refuses. Severity: high

- **Unit A:** E3 "confirmation email + confirmation page". It writes "Free cancellation until the end of {pickup - 1 day}", because R15 says "until the end of the day before pickup".
- **Unit B:** E4 "cancel link". It calls `booking.can_tourist_cancel`, which AD-9 defines as "allowed while today in Istanbul is before the day before pickup". That is `today < pickup - 1`, the R16 reading: "From the day before pickup, the cancel link refuses".
- **Both obey the ADs:** A copies the requirement text, which AD-9 does not cover because it is "only the check". B calls the one check.
- **The clash:** R15 and R16 disagree by one day, and AD-9 picks R16 without saying so. For a pickup on Dec 10, the email says the tourist can cancel through the end of Dec 9. On Dec 9 the link refuses. This is a broken promise in the one email a tourist keeps.
- **AD fix (tighten AD-9):**
  - Settle R15 vs R16 with the PM. Record the decision as a RULE.
  - Add `booking.last_cancel_day(reservation) -> date`. `can_tourist_cancel` returns `timezone.localdate() <= last_cancel_day(r)`.
  - Every email, page and refusal message that states the deadline renders `last_cancel_day`. None computes it.

## 3. Blocked ranges: the office's last blocked day is bookable. Severity: high

- **Unit A:** E2 "block dates" form. The office enters "from Dec 10 to Dec 12" in a form like the search form. The view passes the two dates to `booking.add_block(car, start, end)`.
- **Unit B:** E2/E3 overlap check and search. `overlapping` treats ranges as `[start, end)` (AD-2), so a block of 10 to 12 frees Dec 12.
- **Both obey the ADs:** the half-open convention is applied as written. Nothing says how a *block's* user input maps to it.
- **The clash:** for a rental, `[pickup, return)` matches how people think, because the car comes back on the return day. A block is "days the car is unavailable", which people read as inclusive. The office believes Dec 12 is blocked, and a tourist books a pickup on Dec 12. A third story, the block list, may show "Dec 10 - Dec 12" or "Dec 10 - Dec 13" depending on who builds it.
- **AD fix (tighten AD-2 and the Dates convention):** "`Block.start`/`Block.end` are stored half-open. The block form asks for *first blocked day* and *last blocked day* (inclusive) and stores `end = last + 1`. Every block display shows `end - 1`. One pair of helpers in `booking.py` does the conversion." State also whether a block may start on the return day of a booking. Under `[start, end)` it may.

## 4. Two writers of `Car.status`, unlocked. Severity: high

- **Unit A:** E2 "office removes a car" (R6). It is a view in `views/office.py`. It checks "no future confirmed bookings" and sets `status=removed, removed_by=office`. That is legal: the design-paradigm note restricts writes only for "entities named in AD-1 and AD-2", and `Car` is not one of them.
- **Unit B:** E3 `create_reservation` (AD-1): it locks the car row, checks `listed()`, checks `overlapping`, and creates the reservation.
- **Unit C:** E4 `offices.remove_listing` (AD-6), the owner's version, which keeps bookings.
- **Both obey the ADs:** A writes a non-AD-1 entity from a view. B locks as told. C goes through a service.
- **The clash:**
  - A takes no lock. A reads "no future bookings", B commits a booking, then A commits the removal. The result is a removed car with a future confirmed booking, which R6 forbids. The tourist holds a booking for a car the office has "deleted".
  - The two removal paths have different rules: the office path refuses when bookings exist, the owner path keeps them. They are written in two files with two sets of emails, and the owner path emails the office a reason that is stored nowhere.
- **AD fix (new AD, "car lifecycle has one owner"):**
  - "`Car.status` changes only through `offices.remove_car(car, by=OFFICE|OWNER, reason=None)`. It runs under the same `select_for_update` car lock as AD-1. With `by=OFFICE` it refuses if `booking.has_future_confirmed(car)`. With `by=OWNER` it keeps bookings, stores `removed_reason` and emails the office."
  - Extend the design-paradigm write rule from "entities named in AD-1 and AD-2" to "every status field".

## 5. Office identity: created as one username, logged in as another. Severity: high

- **Unit A:** E1 `offices.approve_office`. It creates `User(username=<slug of business name>, email=office.email)`. AD-5 says only "creates the user from the application email".
- **Unit B:** E1 "office login". It uses Django's `LoginView` at `/office/login/` (AD-5) and labels the field "Email". `LoginView` authenticates on `username`.
- **Both obey the ADs.**
- **The clash:**
  - If A sets `username` to anything but the email, no office can log in.
  - If A sets it to the raw email, `Office@Firm.com` and `office@firm.com` are different users.
  - Two applications with one email make the second approval fail on the unique username, inside the admin action.
  - R4 requires email-and-password login.
- **AD fix (tighten AD-5):** "The office user's `username` is the lower-cased, stripped application email. `Office.email` is unique, case-insensitive, and checked at application time (R1). Approval refuses if a user with that username exists. Office login authenticates by that normalized email."

## 6. No transition table: reinstating a suspended office creates a second user. Severity: high

- **Unit A:** E1 `offices.suspend_office`. It sets `status=suspended`. It might also set `user.is_active=False`, which nothing forbids.
- **Unit B:** E1 or E4 "owner reinstates an office". There is no `reinstate_office` in AD-6, so the builder offers the existing "approve" action on suspended offices. `approve_office` creates the user (fails on the one-to-one link, or creates an orphan), and emails a new set-password link.
- **Both obey the ADs:** AD-6 lists the actions and the statuses convention lists the values. Neither says which moves are legal.
- **The clash:** approve on suspended, approve on rejected (R2 says rejection "allows no login"), suspend on applied, reject on approved: every one is reachable. A second user, or a set-password email to an office already in use, are the likely results. If A deactivates the user and the reinstate path only flips `Office.status`, login stays broken.
- **AD fix (new AD, "status transitions are explicit"):**
  - Office: `applied -> approved | rejected`, `approved -> suspended`, `suspended -> approved` (`reinstate_office`: no new user, no set-password email). `rejected` is terminal.
  - Car: `active -> removed`. Restoring a car is owner-only, if it is allowed at all.
  - Reservation: `confirmed -> cancelled` only.
  - Each service checks the source status (see pair 1).
  - "Login gating reads `Office.status` only. Services never toggle `User.is_active`."

## 7. Migration order: unique `cancel_token` on live v1 rows, and a purge two epics late. Severity: high

- **Unit A:** E3 adds `Reservation.cancel_token` (unique, default `secrets.token_urlsafe`), `status` (default confirmed) and the AD-8 snapshot fields, which are non-null.
- **Unit B:** E5 runs the AD-13 data migration "after the one that adds `Car.office`", which deletes v1 cars and their reservations.
- **Both obey the ADs:** AD-13 sets the purge's order only relative to `Car.office`. It does not set it relative to other migrations.
- **The clash:**
  - Production already holds v1 reservations. Django evaluates a callable default once for `AddField`, so every existing row gets the same token and the unique constraint fails. The deploy breaks on MySQL.
  - The snapshot fields need values for v1 rows that have none.
  - Between E2 and E5, v1 cars with `office=NULL` sit in the database. Office and owner queries meet null offices, and the AD-8 code (`car.office.name`) raises on them.
- **AD fix (tighten AD-13):** "The purge of v1 cars and reservations is the first marketplace data migration and runs in epic 1 or 2, before any field is added to `Reservation`." Or, at minimum: "a unique field on an existing table is added nullable, filled per row, then made unique (three migrations)." Also run every migration once against a MySQL copy of the production data before deploy.

## 8. Suspended office: locked out, but its bookings must stay visible. Severity: medium

- **Unit A:** E1 `@office_required`: logged in, linked, and office `approved` (AD-4).
- **Unit B:** E4 office bookings list (R18), decorated with `@office_required` as AD-4 requires.
- **The clash:** R3 says a suspended office's "user cannot add cars, and its confirmed bookings stay valid and visible". That implies the user can still log in and see bookings. AD-4 denies every page. The builder of B either breaks AD-4 or breaks R3.
- **AD fix (tighten AD-4):** "`@office_required` admits approved and suspended offices. `@office_can_edit` (approved only) wraps every page that changes data. Suspended offices see their cars, blocks and bookings read-only."

## 9. Two meanings of "future booking". Severity: medium

- **Unit A:** E2 remove-car rule. The car cannot be removed if it has `confirmed` bookings with `pickup_date >= today`.
- **Unit B:** E4 bookings list "upcoming first". It uses `return_date > today`.
- **The clash:** a car on rent today (pickup yesterday, return tomorrow) is "not future" for A, so the office removes it mid-rental. If the check moves into the lifecycle service (pair 4), a third version appears there.
- **AD fix (tighten AD-2):** "`booking.has_future_confirmed(car)` and `booking.upcoming(qs)` are the only definitions. A booking is current or future while `return_date > timezone.localdate()`."

## 10. The office's email address is in no allowed source. Severity: medium

- **Unit A:** E3 new-booking email to the office (R13).
- **Unit B:** E4 cancellation email to the office (R17, R22).
- **Both obey the ADs:** AD-8 says "emails ... read the snapshot, never the live car or office", but the snapshot has the office's name, address and phone and *not its email*. A adds `office_email` to the snapshot. B reads `reservation.car.office.email` and so breaks AD-8. Or both do the opposite.
- **The clash:** the office changes its email, or the owner corrects it (pair 15). New-booking emails then go to the new address and cancellations of older bookings go to the old one, or the reverse.
- **AD fix (tighten AD-8 / AD-10):** "Snapshots are for what the *tourist* was shown. Recipients are always live: the office's email is `reservation.car.office.email` at send time, and the tourist's is `reservation.email`. Emails to a suspended office are still sent."

## 11. The price the tourist saw is not the price stored. Severity: medium

- **Unit A:** E2 office edits the daily price at any time (R6).
- **Unit B:** E3 reserve form. GET shows a total from `pricing.py`. POST calls `create_reservation`, which recomputes the total from the live car (as v1 `booking.py` does).
- **The clash:** AD-8 is titled "snapshots what the tourist saw", but it snapshots what the server computes at POST. A price edit between GET and POST books the tourist at a price they never saw. The `TRY_PER_USD` rate can also change in between.
- **AD fix (tighten AD-8):** "The reserve form posts the total in TRY that it displayed. `create_reservation` recomputes it under the lock and raises `BookingUnavailable`-style `PriceChanged` if the two differ. The view shows the new price and saves nothing."

## 12. The set-password email goes around `notifications.py`. Severity: medium

- **Unit A:** E1 `approve_office`. Following AD-5 ("built with Django's password-reset token views"), it calls `PasswordResetForm(...).save()`. That sends mail at once, through `registration/password_reset_email.html`, inside the admin action's transaction.
- **Unit B:** E1 notifications. AD-10 says every email is a function in `notifications.py`, templated in `templates/emails/`, sent on commit.
- **The clash:**
  - The most important email in onboarding is the only one that is not on commit. A failed approval still sends a working link.
  - Its template and styling differ from every other email.
  - "The owner resets forgotten passwords" (R4) gets a third path. That might be the owner typing a password in the admin, so the owner then knows it.
  - Django's default `PASSWORD_RESET_TIMEOUT` (3 days) leaves an office that opens the email late with a dead link and no stated recovery.
- **AD fix (tighten AD-5 / AD-10):** "`notifications.send_set_password(user)` builds the link with `default_token_generator` and `urlsafe_base64_encode`, renders `emails/set_password.*`, and is queued on commit. Approval and the owner's 'resend set-password link' admin action both call it. The owner never sets an office password."

## 13. Photos saved before the car has an id. Severity: medium

- **Unit A:** E2 "add car" saves the car and its 1-5 photos from one form (R5).
- **Unit B:** E2 `photos.save_photo` with `upload_to="cars/<car id>/"` (AD-11).
- **The clash:**
  - If photos are processed before `car.save()`, every new car's files land in `cars/None/`.
  - If the transaction rolls back after files are written, orphan files stay on disk.
  - "1-5 per car" has no enforcing owner. The edit story can delete the last photo, and `listed()` does not check for photos.
- **AD fix (tighten AD-11):**
  - "`photos.save_car_with_photos(car, files)` saves the car first, then the photos, in one transaction. `upload_to` is a callable `cars/<car.pk>/<uuid>.jpg`."
  - "`photos.py` refuses to leave a car with 0 or more than 5 photos."

## 14. An office edits or re-lists a car the owner removed. Severity: medium

- **Unit A:** E2 office car edit: `get_object_or_404(Car, pk=pk, office=request.office)` (AD-4). That matches removed cars as well.
- **Unit B:** E4 owner `remove_listing` sets `status=removed, removed_by=owner` (R20).
- **The clash:** AD-4 scopes by office, not by status. A "restore" button or an editable status in the office form legally undoes the owner's removal. At the least, an office edits a car the owner pulled.
- **AD fix:** "Office pages list and edit only `status=active` cars. Only the owner may move a car out of `removed`, and only if `removed_by=owner`." This belongs in the transition AD (pair 6).

## 15. Owner edits `Office.email` and identity drifts. Severity: medium

- **Unit A:** E1 Office admin. Status is read-only (AD-6), so the other fields, including email, are editable.
- **Unit B:** E1 login by normalized email (pair 5).
- **The clash:** the owner fixes a typo in `Office.email`. `User.username` still holds the old email. The office cannot log in with the address it sees, and notifications go to the new one.
- **AD fix (AD-6):** "After approval `Office.email` is read-only in the admin. `offices.change_office_email(office, email)` updates `Office.email` and the user's username and email together."

## 16. SQLite tests cannot see a missing lock. Severity: medium

- **Unit A:** E3 or E4 service tests on SQLite (AD-12). There, `select_for_update` is ignored and `IMMEDIATE` serializes every write transaction.
- **Unit B:** production on MySQL InnoDB.
- **The clash:**
  - A `cancel_reservation`, `add_block` or `remove_car` that forgets `select_for_update` passes every test, because SQLite serializes anyway. On MySQL it races.
  - The isolation level is not pinned. If someone sets `REPEATABLE READ`, a non-locking read made before the lock fixes the snapshot, and the overlap check misses a booking committed meanwhile.
- **AD fix (AD-1 / AD-12):**
  - "MySQL `isolation_level` is set to `read committed` in settings."
  - "Every AD-1 function obtains the car with one helper, `booking._lock_car(car_id)`, so no function can skip the lock."
  - "Before launch, one concurrency test is run against MySQL."

## 17. Suspension takes no car lock. Severity: low

- **Unit A:** E1 `suspend_office` updates the `Office` row only.
- **Unit B:** E3 `create_reservation` locks the car and checks `listed()`.
- **The clash:** a booking can commit just after suspension commits if B read the office before A's commit. The window is small, and R3 keeps existing bookings valid anyway. It still breaks "at once".
- **AD fix (AD-1):** lock with `Car.objects.select_for_update().select_related("office")` (MySQL locks the joined office row), or have `suspend_office` lock the office's cars.

## 18. `on_commit` emails in tests. Severity: low

- **Unit A:** E3 tests assert on `mail.outbox` through a service, inside `TestCase`. `on_commit` never fires there, so the outbox is empty. The author drops the assertion.
- **Unit B:** E4 tests call `notifications.*` directly and pass, while the service never actually queues the mail.
- **AD fix (Tests convention):** "Email assertions go through the service, wrapped in `self.captureOnCommitCallbacks(execute=True)`."
