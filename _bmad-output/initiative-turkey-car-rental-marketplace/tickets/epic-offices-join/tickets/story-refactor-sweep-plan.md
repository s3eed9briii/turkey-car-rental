---
title: 'Refactor sweep'
type: refactor
ticket: '8'
created: '2026-11-29'
status: done
baseline_revision: '1dc0d31'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Stories 1–7 left small inconsistencies and deferred items.

**Approach:** Scoped at its start from an epic-wide review (all of epic 1 since a18a9d5): fix what it found, tidy the email module, and add one end-to-end test of the office journey.

## Boundaries & Constraints

**Always:** behaviour visible to tourists unchanged; all tests pass. **Never:** new features (scope pushed out becomes a new story).

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `notifications.py` -- Reply-To per email (owner replies to the office), shared helpers for office emails, `_deliver` fallback fixed, blank lines
- [x] `models.py` -- `Office.can_get_password_link` (used by offices.py and resend), `Office.clean` limits email to the username size (admin edits too)
- [x] `admin.py` -- offices cannot be deleted (would orphan the login); generic "not resent" message
- [x] docstrings and the stale settings email comment
- [x] `tests/test_office_journey.py` -- apply → approve → set password → log in → suspend → reinstate, end to end

**Acceptance Criteria:**
- All tests pass and the apply-approve-login flow works end to end (test_office_journey).

## Implementation Notes

- Deferred, not changed: car-card title stays 19px and `--rounded-sm` 4px (v1 sizes; DESIGN.md says h2 18px and only `rounded.md`).
- Open for Saeed: a rejected office cannot apply again with the same email (it gets "An office with this email has already applied"). Kept as is.
- Tip for testing by hand: logging in at /office/login/ replaces an admin session in the same browser; use a second browser or a private window.

## Plan Change Log

## Review Triage Log

- Epic review (1 lens) found 7 items; fixed 1 (reply-to), 2 (no delete), 4 (message), 5 (email length); kept 3 (re-apply, for Saeed) and 6 (banner wording matches EXPERIENCE.md); 7 noted above.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (146)
