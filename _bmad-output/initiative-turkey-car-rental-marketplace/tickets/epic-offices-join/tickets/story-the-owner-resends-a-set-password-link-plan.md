---
title: 'The owner resends a set-password link'
type: feature
ticket: '7'
created: '2026-11-29'
status: done
baseline_revision: 'cd49629'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** An office that forgot its password, or lost the approval email, has no way back in.

**Approach:** An owner-only admin action "Email a new set-password link" calls `offices.send_password_link(office)`, which, for an approved office with a user, queues `notifications.office_password_link` (a fresh one-time link, never stored). The link opens the same set-password page. No self-service reset page exists.

## Boundaries & Constraints

**Always:** AD-5, AD-6, AD-10; only approved offices get a link (the set-password page refuses others anyway); the link is redacted from the stored email.

**Never:** no "forgot password" page; no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `offices.py` -- send_password_link
- [x] `notifications.py` + template -- office_password_link
- [x] `admin.py` -- action
- [x] tests

**Acceptance Criteria:**
- Given an approved office with a password, when the owner runs the action, then the office gets one email whose link sets a new password, and the old password stops working.
- Given a suspended, applied or rejected office, when the owner runs the action, then nothing is sent and it is reported as skipped.
- Given /office/, then there is no public "forgot password" page.

## Implementation Notes

- `offices.send_password_link` re-reads the office and sends only for an approved office with a user; the link is redacted from the stored body and rebuilt fresh on resend (`REBUILT_ON_RESEND`).
- Setting a new password through the link invalidates the old password and the link itself (Django's token includes the password hash).

## Plan Change Log

## Review Triage Log

- Reviewed together with the epic (1 lens, after commit 1dc0d31): no bugs in this story's code; epic findings went to story 1.8.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
