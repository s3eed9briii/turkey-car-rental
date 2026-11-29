---
title: 'The owner approves or rejects an office and it sets a password'
type: feature
ticket: '4'
created: '2026-11-29'
status: done
baseline_revision: 'e33a9de3e1d8c297ec2e7fc1879d3249e3fe8087'
route: full
route_source: auto
risk: medium
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The owner cannot accept or refuse an office, and an accepted office has no way to get a password.

**Approach:** `offices.approve` and `offices.reject` (row lock, re-read status, act only on `applied`) run as admin actions. Approval creates the one office user (username = email = application email, unusable password, not staff), links it with `Office.user` (one-to-one) and emails a set-password link (`default_token_generator`). Rejection emails the office. The set-password page is Django's `PasswordResetConfirmView` at `/office/set-password/<uidb64>/<token>/`, restyled.

## Boundaries & Constraints

**Always:** AD-5, AD-6, AD-14: transitions only `applied → approved | rejected`; repeating an action changes nothing and sends nothing; refuse approval when a user with that username already exists; emails via notifications.py after commit; EXPERIENCE copy "Choose your password".

**Never:** no login page or office home (story 5); no self-service "forgot password" page; no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `models.py` + migration -- `Office.user`
- [x] `offices.py` -- approve, reject
- [x] `notifications.py` + templates -- office_approved (with link), office_rejected
- [x] `admin.py` -- Approve and Reject actions; user read-only
- [x] `views/office.py`, `office_urls.py`, templates -- set-password and done pages
- [x] tests

**Acceptance Criteria:**
- Given an applied office, when the owner approves it, then exactly one non-staff user with an unusable password exists, the office is approved, and the office gets one email whose link sets the password.
- Given an approved office, when approved again, then nothing changes and no email is sent.
- Given an applied office, when rejected, then it is rejected, emailed, and has no user.
- Given a used or bad link, when opened, then the page says the link no longer works.

## Implementation Notes

- Approval refuses (OfficeError, shown in the admin) when a user with that username exists, so an office can never take over the owner's or another account.
- Set-password uses Django's `PasswordResetConfirmView` (token moved out of the URL, one use, 3 days); `get_user` accepts only approved offices' users.
- Stored email bodies replace the one-time link with "[one-time link removed]"; resending a failed approval email builds a fresh link (`EmailLog.kind`).
- `field.html` never echoes a password value.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit a4c4e33), 6 findings, all fixed in the story 1.5 commit: link no longer stored in EmailLog and rebuilt on resend; set-password refuses non-approved offices and non-office users; user-create race gives OfficeError, not 500; approve/reject and the email log are owner-only; deploy check uses getattr; tests for each.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
