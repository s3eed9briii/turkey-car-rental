---
title: 'The owner suspends and reinstates an office'
type: feature
ticket: '6'
created: '2026-11-29'
status: in-review
baseline_revision: '0fb04f0'
route: full
route_source: auto
risk: low
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The owner cannot pause a bad office without deleting it.

**Approach:** `offices.suspend` (approved → suspended) and `offices.reinstate` (suspended → approved) as owner-only admin actions; each emails the office once on a real change. A suspended office's user still logs in, sees the paused banner on every office page, and `@office_required(changes=True)` pages refuse it (403). Reinstating reuses the same user.

## Boundaries & Constraints

**Always:** AD-4, AD-6, AD-14; EXPERIENCE copy "Your office is paused. You can see your bookings; contact us to reactivate."

**Never:** no cars or listings yet (hiding a suspended office's cars is checked in epic 2); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `offices.py` -- suspend, reinstate
- [x] `notifications.py` + templates -- office_suspended, office_reinstated
- [x] `admin.py` -- Suspend and Reinstate actions
- [x] `views/office.py`, `office/base.html` -- changes=True option, paused banner
- [ ] tests

**Acceptance Criteria:**
- Given an approved office, when suspended, then its user logs in, sees the paused banner, and change pages answer 403.
- Given a suspended office, when reinstated, then it is approved with the same user and the banner is gone.
- Given a repeated action, then nothing changes and no email is sent.

## Implementation Notes

- `office_required(changes=True)` is ready for epic 2's change pages; tested with a small decorated view.
- Suspend and reinstate email the office ("Your office is paused" / "Your office is active again"); banner lives in `office/base.html`, pages fill `office_content`.

## Plan Change Log

## Review Triage Log

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
