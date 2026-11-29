---
title: 'An office user logs in and sees only their office'
type: feature
ticket: '5'
created: '2026-11-29'
status: done
baseline_revision: 'a4c4e3344daa31cda535495a4de827c04174e8f6'
route: full
route_source: auto
risk: medium
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** An approved office has a password but nowhere to log in, and office pages need one rule that keeps each office to its own data.

**Approach:** `LoginView` at `/office/login/` (email + password, email lower-cased; only users whose office is approved or suspended get in; "Your office is not approved yet." otherwise), `LogoutView` (POST) at `/office/logout/`, `@office_required` (AD-4: sets `request.office`; anonymous → login; a user with no allowed office → 403), and the office home at `/office/` with "Upcoming bookings" ("No bookings yet.") and "Your cars" sections. Office pages share an `office/base.html` whose header adds "Office" and a Log out button.

## Boundaries & Constraints

**Always:** AD-4, AD-5; EXPERIENCE copy and laptop-first layout (full 1080px on office pages, usable on a phone); the owner's admin session is never logged out by visiting /office/.

**Never:** no cars or bookings data yet (epics 2–3); no self-service password reset; no new dependencies.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `forms.py` -- OfficeLoginForm
- [x] `views/office.py`, `office_urls.py`, settings LOGIN_URL -- login, logout, office_required, home
- [x] `templates/office/` -- base, login, home; set-password done links to login
- [x] `site.css` -- office header and sections
- [ ] tests

**Acceptance Criteria:**
- Given an approved office's user, when they log in with their email in any case, then they land on their home page with both empty sections.
- Given an applied or rejected office's user, when they log in, then they see "Your office is not approved yet." and stay logged out.
- Given an anonymous visitor, when they open /office/, then they are sent to the login page.
- Given the owner logged in to the admin, when they open /office/, then they get 403 and stay logged in.

## Implementation Notes

- `@office_required` raises 403 for a logged-in non-office account without logging it out, so the owner's admin session survives a visit to /office/.
- Not-approved message shows only after a correct password; applied offices have no usable password, so it reveals nothing.
- Office header and sections reuse `.page-message`, new `.button-secondary` and `.office-section`; checked at laptop and phone width with a dev session.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit 0fb04f0), 8 findings. Fixed in the story 1.6 commit: data migration 0009 removes links from bodies stored before redaction; resend rebuilds an approval email only for a still-approved office; the replaced row gets status "replaced" with the new row's id; a link missing from the body is logged and not stored; dead "inactive" message removed; office email limited to 150 characters (username size); stronger resend tests. Accepted: not-approved message after a correct password (no enumeration risk).

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
