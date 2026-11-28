---
title: 'The confirmation page shows the saved booking'
type: feature
ticket: '8'
created: '2026-11-28'
status: built
baseline_revision: '673f8aa56236ad87628d338e3d3cb04e89f98528'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/EXPERIENCE.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** After booking, Anna sees only a heading; the climax of her journey (R9) does not show what she booked or reassure her that she owes nothing yet.

**Approach:** Complete the confirmation page story 7 created: the pixel checkmark stamp that plays once, "Your reservation is saved", the lead line, a small photo slot, the stored booking details (car, pickup, return, name, email, total in TRY and ≈ USD) and the reassurance message, as in the approved mockup.

## Boundaries & Constraints

**Always:** details come from the saved reservation only (stored `total_try` and `total_usd`, never recalculated); the page is found through the visitor's session as story 7 set up; copy verbatim from EXPERIENCE.md: "Your reservation is saved", "Here are the details of your booking request.", "No payment needed now. We've saved your booking request."; total as "2,900 TRY · ≈ $67" with the USD note; the stamp per DESIGN.md `checkmark-stamp` (44px box, 4px pixels, once in about 0.4s in 3 stepped frames, never loops, `aria-hidden`), showing its final frame under `prefers-reduced-motion: reduce`; the small photo slot per DESIGN.md `photo-slot-small`, decorative; the panel per DESIGN.md `confirmation-details`; CSS-only animation, no JavaScript; no replay control.

**Never:** no confirmation email; no edit or cancel actions; no other booking's data on the page; no change to models, `booking.py` or `pricing.py`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| After booking | Anna booked the Corolla 4 → 6 Dec | Stamp, heading, lead, photo slot, Car, Pickup "Fri 4 Dec · Istanbul", Return "Sun 6 Dec · Istanbul", Name, Email, Total "2,900 TRY · ≈ $67", USD note, success message | No error expected |
| Reload | refresh the confirmation page | Same page; still exactly 1 reservation | No error expected |
| Rate changed later | rate set to 50 after booking | Still "≈ $67" (stored) | No error expected |
| Other browser | no booking in this session | Redirect to Search; no one's data shown | No crash |
| Reduced motion | `prefers-reduced-motion: reduce` | Stamp shown complete, no animation | No error expected |

</frozen-after-approval>

## Code Map

- `rentals/views.py` `confirmation` -- already loads the session's reservation with its car; pass `days`.
- `rentals/templates/rentals/confirmation.html` -- minimal today; build the panel: stamp row (stamp + `<h1>`), lead, `photo-slot photo-slot-small`, `summary-rows` (reuse story 7's rows), USD note, `page-message page-message-success`.
- `rentals/static/rentals/site.css` -- `.confirmation` panel (surface, 1px line border, `--rounded-md`, 22px 16px padding), `.stamp-row`, `.stamp-box` (44px, success tint, 1px success border, `--rounded-sm`), `.stamp-mark` 4px-pixel checkmark via box-shadow, `@keyframes stamp` with `steps()`: scale 2.2 → 1.6 → 0.85 → 1, `animation-iteration-count: 1`, reduced-motion override; `.photo-slot-small` (160px, 16:9, 1px border, no bleed).
- Mockup `key-screens-taxi-signal.html` lines 143–180 -- confirmation, stamp CSS and keyframes to match.
- `rentals/tests.py` -- story 7's confirmation test only checks a redirect; add the matrix rows.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/views.py` -- days for the total label -- data for the page
- [ ] `rentals/templates/rentals/confirmation.html` -- the full confirmation -- Anna's climax
- [ ] `rentals/static/rentals/site.css` -- panel, stamp and its one-time animation, small photo slot -- matches the mockup
- [ ] `rentals/tests.py` -- matrix rows; the stamp CSS runs once and has the reduced-motion rule -- proves R9

**Acceptance Criteria:**
- Given Anna has just booked, when the confirmation opens on her phone, then the pixel checkmark stamps in once and she sees her car, dates, name, email, total and "No payment needed now. We've saved your booking request.", as in the mockup.
- Given reduced motion is on, when the page opens, then the checkmark appears complete without moving.

## Implementation Notes

- Run unattended at Saeed's request; no approval checkpoint. Implemented directly in the parent session.
- Reuses story 7's `.summary-rows` for the details and `.page-message` for the reassurance; adds `.page-message-success` (removed from story 7 by its review).
- Car row shows "Toyota Corolla · Automatic" as in the mockup; Name and Email rows added per R9 (EXPERIENCE.md assumption).
- Browser check at 375px with the test booking made in story 7's check: panel, stamp, small photo slot, rows, USD note and success message match the mockup. A first computed-style read caught the stamp before it had played in the preview pane; `getAnimations()` then showed it finished at 400ms, and the final frame (scale 1, opacity 1) shows the green checkmark.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 0 medium, 4 low, 0 false, 0 maybe-false. All patched; 67 tests pass.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| `setUp` never checked that the booking POST succeeded | low | patch | Asserts the redirect to confirmation and exactly one reservation. |
| `assertNotContains` on a 302's empty body could never fail | low | patch | Removed; the redirect assertion stays. |
| Reduced-motion check matched a substring anywhere after the media query, and not the final-frame values | low | patch | Checks inside the media block for `animation: none; transform: none; opacity: 1`. |
| Keyframe values (2.2, 1.6, 0.85, 1) untested | low | patch | Asserts the three stepped frames and the resting frame. |

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass

**Manual checks (if no CLI):**
- Book a car in the browser at phone width: the stamp plays once; reload shows the same page; with reduced motion emulated the stamp is static.
