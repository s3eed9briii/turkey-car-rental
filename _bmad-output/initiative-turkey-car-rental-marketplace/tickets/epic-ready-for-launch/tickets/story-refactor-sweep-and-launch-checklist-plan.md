---
title: 'Refactor sweep and launch checklist'
type: refactor
ticket: '4'
created: '2026-11-29'
status: done
baseline_revision: 'fa8b2fd'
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

**Problem:** Epic 5 needs a review pass, one test of the whole marketplace, and a clear list of what still gates the launch.

**Approach:** Fix what an epic-wide review found, add `test_marketplace_journey` (office joins, lists a car with a photo, tourist books and cancels, owner removes the listing and pauses the office, no email fails), and record the launch checklist.

## Boundaries & Constraints

**Always:** all tests pass. **Never:** new features.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] backup: the MySQL dump is gzip-compressed as it streams (it was not: the file would not unzip); password in a private temporary file, not the environment; SQLite copy closed; refuses to back up a local file when the live settings are missing
- [x] DEPLOY.md: settings in a private `~/.cars-env` sourced by the console, the backup task and updates; `SITE_URL` on `www`; tests on MySQL with `DJANGO_DEBUG=True` (no https redirect); disk quota and HSTS notes
- [x] privacy notice: server logs (IP addresses) and what the site owner sees
- [x] `tests/test_marketplace_journey.py`; backup tests for the MySQL path

**Acceptance Criteria:**
- All tests pass and the three-sided flow works end to end in one test.

## Implementation Notes

### Launch checklist (for Saeed)

1. MySQL on the EU account is 8.4 or newer (`SELECT VERSION();`, DEPLOY.md step 2).
2. A lawyer approved privacy notice and terms; then `DJANGO_LEGAL_TEXT_FINAL=true` (OQ-5 to OQ-10, OQ-8 data retention).
3. Domain bought, Brevo domain authenticated (SPF, DKIM, DMARC) (OQ-13).
4. `check --deploy` shows no errors; full tests pass on MySQL (DEPLOY.md steps 6–7).
5. A real restore from a `.sql.gz` and a media archive tested (step 10).
6. The walk-through in step 11 done on a phone; no failed emails.
7. The v1 free site deleted after the new domain works (step 12).

## Plan Change Log

## Review Triage Log

- Epic review (1 lens): 7 issues, all fixed.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (261)
