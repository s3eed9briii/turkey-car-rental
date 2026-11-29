---
title: 'The owner approves or rejects an office and it sets a password'
type: feature
ticket: '4'
created: '2026-11-29'
status: in-review
baseline_revision: 'e33a9de3e1d8c297ec2e7fc1879d3249e3fe8087'
route: full
route_source: auto
risk: medium
review: ''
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
- [ ] tests

**Acceptance Criteria:**
- Given an applied office, when the owner approves it, then exactly one non-staff user with an unusable password exists, the office is approved, and the office gets one email whose link sets the password.
- Given an approved office, when approved again, then nothing changes and no email is sent.
- Given an applied office, when rejected, then it is rejected, emailed, and has no user.
- Given a used or bad link, when opened, then the page says the link no longer works.

## Implementation Notes

## Plan Change Log

## Review Triage Log

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
