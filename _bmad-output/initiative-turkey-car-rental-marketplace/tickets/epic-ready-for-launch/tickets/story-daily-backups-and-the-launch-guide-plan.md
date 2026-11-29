---
title: 'Daily backups and the launch guide'
type: feature
ticket: '3'
created: '2026-11-29'
status: done
baseline_revision: 'c62ee3f'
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

**Problem:** There are no backups, and DEPLOY.md still describes the v1 free site.

**Approach:** `manage.py backup` writes a dated database dump (mysqldump, gzip; SQLite copy on a PC) and a photo archive into `~/backups/`, deleting its own files older than 14 days; a daily PythonAnywhere task runs it. DEPLOY.md is rewritten for the EU Developer account: accounts, MySQL 8.4 check, settings, Brevo with SPF/DKIM/DMARC, domain and HTTPS, tests on MySQL, backups and a restore test, a full walk-through, cutover from v1 and updates (AD-12, AD-13).

## Boundaries & Constraints

**Always:** secrets only in environment variables; the MySQL password never on a command line. **Never:** accounts created for Saeed.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `management/commands/backup.py` + tests
- [x] settings `DJANGO_DB_TEST_NAME` (PythonAnywhere names start with `username$`)
- [x] `DEPLOY.md`

**Acceptance Criteria:**
- The backup writes both files, its database copy has our tables, and only its own files older than 14 days are deleted.

## Implementation Notes

- The MySQL branch of the backup can only be tried on PythonAnywhere (step 10 of DEPLOY.md has the restore test).

## Plan Change Log

## Review Triage Log

- Reviewed with epic 5 at story 5.4.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (258)
