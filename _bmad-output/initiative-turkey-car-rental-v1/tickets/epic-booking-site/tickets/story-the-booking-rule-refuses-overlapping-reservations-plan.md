---
title: 'The booking rule refuses overlapping reservations'
type: feature
ticket: '2'
created: '2026-11-28'
status: built
baseline_revision: '7f56bd9921800b519603a38f56587cee8d4ab146'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Nothing stores a reservation yet, and the riskiest rule in the app (R10: never two overlapping bookings of the same car, even when two people submit at the same moment) has no home; the trip price (R4, R9) has no single source either.

**Approach:** Add a `Reservation` model, one pricing module (rental days, TRY total, whole-dollar USD at one rate setting) and one booking function that checks for overlap and saves inside a single SQLite `IMMEDIATE` transaction, storing the TRY and USD totals. No pages: later stories call these.

## Boundaries & Constraints

**Always:** overlap means each booking starts before the other's return date, so a booking may start on another's return day; the overlap check and the insert run in one `transaction.atomic()` block with SQLite `"transaction_mode": "IMMEDIATE"`; a refused booking saves nothing; totals are computed by the pricing module and stored as whole numbers at booking time; the TRY-to-USD rate is one setting in `settings.py`; USD rounds half up to whole dollars; plain, commented code for a beginner.

**Never:** no views, URLs, templates, forms or admin (stories 4–9); no date-against-today validation (story 4 owns R2 for input; the booking function only refuses a return on or before pickup); no new dependencies; no change to the `Car` seed data.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Free car | Corolla, Fri 4 Dec → Sun 6 Dec, no bookings | Saved; total_try 2900, total_usd at the rate | No error expected |
| Overlap | Corolla booked 4→6 Dec; new 5→7 Dec | Refused; still 1 reservation | Raises `BookingUnavailable` |
| Overlap inside | booked 4→8; new 5→6 | Refused | Raises `BookingUnavailable` |
| Back-to-back | booked 4→6; new 6→8 | Saved; 2 reservations | No error expected |
| Other car | Corolla booked 4→6; Clio 4→6 | Saved | No error expected |
| Bad range | return on or before pickup | Refused; nothing saved | Raises `ValueError` |
| Simultaneous | two threads book Corolla 4→6 at once | Exactly one saved | The other raises `BookingUnavailable` |
| Rate change | book, then change the rate setting | Stored totals unchanged; new quotes use the new rate | No error expected |

</frozen-after-approval>

## Code Map

- `carrental/settings.py` -- `DATABASES['default']` (line 77) is plain SQLite: add `OPTIONS = {"transaction_mode": "IMMEDIATE", "timeout": 20}` and `TEST = {"NAME": BASE_DIR / "test_db.sqlite3"}` (a file test database, so threads in the concurrency test use real separate connections; the in-memory shared-cache default does not lock like a file). Add `TRY_PER_USD = Decimal("43")` near the end with a comment that it is a sample rate, changed in this one place (R5).
- `rentals/models.py` -- keep `Car`. Add `Reservation`: `car` (FK to Car, `on_delete=PROTECT`, `related_name="reservations"`), `pickup_date`, `return_date` (DateField), `name` (CharField 100), `email` (EmailField), `total_try`, `total_usd` (PositiveIntegerField), `created_at` (auto_now_add); `Meta.ordering = ["pickup_date", "id"]`; `__str__` "Corolla, 2026-12-04 → 2026-12-06".
- `rentals/pricing.py` -- new: `rental_days(pickup, return_date)`, `trip_total_try(car, pickup, return_date)`, `try_to_usd(amount_try)` → int, half-up, reading `settings.TRY_PER_USD` at call time.
- `rentals/booking.py` -- new: `BookingUnavailable(Exception)`; `overlapping(car, pickup, return_date)` queryset (`pickup_date__lt=return_date, return_date__gt=pickup`); `create_reservation(car, pickup, return_date, name, email)` → `Reservation`, the only place a reservation is saved. Stories 5 and 7 reuse `overlapping` and `create_reservation`; stories 6 and 8 reuse `pricing`.
- `rentals/migrations/0003_reservation.py` -- generated.
- `rentals/tests.py` -- add tests; keep the 9 existing ones.
- `.gitignore` -- add `test_db.sqlite3`.

## Tasks & Acceptance

**Execution:**
- [ ] `carrental/settings.py` -- IMMEDIATE transaction mode, timeout, file test DB, `TRY_PER_USD` -- the locking and the one rate setting
- [ ] `rentals/models.py` + `makemigrations` -- `Reservation` as in the Code Map -- stores bookings with their totals
- [ ] `rentals/pricing.py` -- days, TRY total, USD conversion -- one source for every price
- [ ] `rentals/booking.py` -- `BookingUnavailable`, `overlapping`, `create_reservation` -- the rule and the only save path
- [ ] `rentals/tests.py` -- one test per matrix row; pricing tests for days (Mon→Thu = 3), half-up rounding and the setting; the simultaneous row uses `TransactionTestCase`, two threads released together by a `threading.Barrier`, each closing its DB connection -- proves R10 and the stored totals
- [ ] `.gitignore` -- `test_db.sqlite3` -- keeps the test file out of git

**Acceptance Criteria:**
- Given the matrix, when `manage.py test rentals` runs, then every row's test passes, including the simultaneous one.
- Given a saved reservation, when the owner later changes `TRY_PER_USD`, then that reservation's `total_try` and `total_usd` are unchanged.

## Implementation Notes

- Implemented directly in the parent session (coding subagent unavailable under the usage limit). All tasks done.
- The simultaneous test widens the check-to-save gap by patching `booking.try_to_usd` (called inside the transaction, between the overlap check and the insert) with a 0.3s sleep, so the race is real, not lucky timing.
- Proof the lock matters: with `transaction_mode` temporarily set to `DEFERRED`, the simultaneous test failed (the second booking hit `OperationalError: database is locked` instead of a clean refusal); with `IMMEDIATE` restored it passes.
- `TransactionTestCase` uses `serialized_rollback = True` so the seeded cars survive its table flush.
- Verification: `check` clean, no pending migrations, 21 tests pass, `test_db.sqlite3` ignored.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 0 medium, 3 low, 0 false, 0 maybe-false. All patched; 21 tests pass.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| Rate-change test checked only `total_usd`, though the criterion names both totals | low | patch | Added the `total_try == 2900` assertion. |
| Half-up rounding test passed a float (`451.5`) that no real caller sends | low | patch | Now uses rate 2 and whole-number 21 → 10.5 → 11. |
| An unexpected error in a booking thread was swallowed, so the failure message hid its cause | low | patch | The thread now records `error: …` in the results, so a lock error shows in the assertion diff. |

## Design Notes

Overlap, with A booked and B new: they overlap when `A.pickup < B.return and B.pickup < A.return`. Back-to-back (B.pickup == A.return) fails the second test, so it is allowed.

`IMMEDIATE` makes SQLite take the write lock when the transaction begins, before the overlap check runs. A second simultaneous booking waits at `BEGIN` (up to `timeout`), then checks, finds the first booking and is refused. Without it, both could check, both see "free", and both insert.

`TRY_PER_USD = 43` is a sample starting rate (the PRD leaves it to the builder); 1,450 TRY → ≈ $34.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py makemigrations --check --dry-run` -- expected: "No changes detected"
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
- `git status --short` -- expected: no `test_db.sqlite3`
