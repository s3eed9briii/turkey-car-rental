---
title: 'Emails go through one recorded module'
type: feature
ticket: '3'
created: '2026-11-29'
status: in-review
baseline_revision: '5c13ec60fae39d4296171b6b33198b57ec9e9773'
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

**Problem:** The owner is not told when an office applies, and later epics need one safe way to send email.

**Approach:** Add `notifications.py` (one function per email, text templates in `templates/emails/`), an `EmailLog` row per send (sent/failed with the error), settings `SITE_URL`, `OWNER_EMAIL`, `DEFAULT_FROM_EMAIL` and production `MAILERS` (Brevo SMTP from env), and `offices.apply()` that saves the office and queues the owner's email on commit. Admin lists emails with a status filter and a "Resend" action.

## Boundaries & Constraints

**Always:** AD-10: emails sent after commit (`transaction.on_commit`), a failed send never undoes the change, links absolute from `SITE_URL`; console mailer in development; secrets only from environment variables.

**Never:** no HTML emails yet; no office or tourist emails (later stories); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `settings.py` -- SITE_URL, OWNER_EMAIL, DEFAULT_FROM_EMAIL, production MAILERS
- [x] `models.py` + migration -- EmailLog
- [x] `notifications.py`, `templates/emails/office_applied.txt` -- send and record
- [x] `offices.py` -- apply() saves and queues the email; view uses it
- [x] `admin.py` -- EmailLog list, Resend action
- [ ] tests

**Acceptance Criteria:**
- Given an application, when it is saved, then one email goes to OWNER_EMAIL after commit with an absolute admin link and a "sent" EmailLog row.
- Given the mailer fails, when an office applies, then the office is saved, the tourist-facing page still says thanks, and the log row is "failed" with the error.
- Given a failed row, when the owner runs Resend, then the email is sent again and the row becomes "sent".

## Implementation Notes

## Plan Change Log

## Review Triage Log

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
