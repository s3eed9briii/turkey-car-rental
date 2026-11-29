---
title: 'Production settings for PythonAnywhere EU'
type: feature
ticket: '2'
created: '2026-11-29'
status: done
baseline_revision: '26acbda'
route: full
route_source: auto
risk: medium
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The settings only know SQLite and the v1 free site; the launch needs MySQL, HTTPS rules and a check that nothing is a placeholder.

**Approach:** `DJANGO_DB_*` switch the database to MySQL (utf8mb4, strict mode); with debug off, Django trusts PythonAnywhere's https header, redirects http to https and sends HSTS (30 days, `DJANGO_HSTS_SECONDS`); `requirements-production.txt` adds mysqlclient 2.3.2; `check --deploy` also refuses a placeholder contact email or operator name.

## Boundaries & Constraints

**Always:** AD-12; your PC and the tests unchanged (SQLite). **Never:** secrets in files.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `settings.py` -- MySQL from env, HTTPS settings
- [x] `requirements-production.txt`
- [x] `checks.py` -- CONTACT_EMAIL, SITE_OPERATOR
- [x] `tests/test_production.py`

**Acceptance Criteria:**
- With `DJANGO_DB_*` set, the engine is MySQL with utf8mb4; `check --deploy` passes with real values (only the optional HSTS subdomain/preload warnings) and fails with placeholders.

## Implementation Notes

- The MySQL driver is not installed on the PC; the tests read the settings without starting Django.
- AD-12: run the full test suite once against the production MySQL before launch (`select_for_update` is skipped on SQLite).

## Plan Change Log

## Review Triage Log

- Reviewed with epic 5 at story 5.4.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (256)
