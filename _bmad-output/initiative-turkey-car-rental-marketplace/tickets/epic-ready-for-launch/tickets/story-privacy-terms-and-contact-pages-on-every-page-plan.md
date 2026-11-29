---
title: 'Privacy, terms and contact pages on every page'
type: feature
ticket: '1'
created: '2026-11-29'
status: done
baseline_revision: '6021ed4'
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

**Problem:** The site has no privacy notice, terms or contact page, which the launch needs (R23).

**Approach:** `/privacy/`, `/terms/`, `/contact/` with plain-English drafts marked "Draft: this text is waiting for legal review." until `DJANGO_LEGAL_TEXT_FINAL` is set; operator name and contact email from settings; a footer on every page; a consent line with links above Reserve and Apply.

## Boundaries & Constraints

**Always:** drafts only; the legal content itself is the lawyer's (prd OQ-5 to OQ-10). **Never:** no cookie banner (no non-essential cookies); no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] settings `SITE_OPERATOR`, `CONTACT_EMAIL`, `LEGAL_TEXT_FINAL`
- [x] `legal/` templates, `legal_page` view, urls
- [x] footer in `base.html`; consent lines on booking and apply forms
- [x] tests

**Acceptance Criteria:**
- Every tourist and office page links the three pages; the booking form shows the privacy line before Reserve.

## Implementation Notes

- The texts are a starting point for the lawyer, not legal advice: data controller name, retention period (OQ-8) and the KVKK/GDPR details must be checked.

## Plan Change Log

## Review Triage Log

- Reviewed with epic 5 at story 5.4.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (252)
