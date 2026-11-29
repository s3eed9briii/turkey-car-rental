---
title: 'Tourist pages use Graphite & Lime and views are a package'
type: refactor
ticket: '1'
created: '2026-11-29'
status: done
baseline_revision: 'a18a9d59285f3c0dcb1f185da73d53daffd7a7ce'
route: full
route_source: auto
risk: low
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/DESIGN.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The tourist pages still use v1's Taxi Signal look, which Saeed replaced with Graphite & Lime, and all views live in one `views.py`, so the office pages coming next would crowd it.

**Approach:** Swap the colour, type and shape tokens in `site.css` for DESIGN.md's Graphite & Lime, replace the pixel car mark with the line car icon and a lime header rule, and split `views.py` into a `views/` package with the tourist views in `views/tourist.py`. No behaviour change.

## Boundaries & Constraints

**Always:** values from DESIGN.md tokens (graphite buttons with white text, lime only as header rule and small tags, Space Grotesk headings, Inter body, 6px radius); keep every page's markup, copy, URLs and behaviour; keep the one-time check mark and the status dot, recoloured; all tests keep their meaning (only colour and header-markup assertions change).

**Decision (Saeed):** fonts are self-hosted: Inter and Space Grotesk woff2 files (latin, variable weight) downloaded once from Google Fonts into `rentals/static/rentals/fonts/` with their OFL licence, loaded by `@font-face`; no request to Google from visitors.

**Never:** no office pages or models (story 2); no layout changes; no new Python dependencies.

</frozen-after-approval>

## Code Map

- `rentals/static/rentals/site.css` -- `:root` tokens lines 6–56: replace colours (background #F5F6F4, surface, text #1E2226, muted #5A6168, line #DADDD9, primary #23272B, on-primary #FFFFFF, accent #B5D334, success #2E6B3A, success-tint #E8F0E2, danger #B3261E, unavailable #ECEDEA, unavailable border #8A9097, disabled #DADDD9), radii to 6px, font stacks (Space Grotesk / Inter); `.button` graphite with white text; `.tag` lime with graphite text; header lime bottom rule; labels in Inter.
- `rentals/templates/rentals/base.html` line 12 -- pixel `car-mark` → inline line car SVG (`aria-hidden`); font loading per Open Questions.
- `rentals/views.py` → `rentals/views/__init__.py` (re-exports) + `rentals/views/tourist.py`; `rentals/urls.py` unchanged.
- `rentals/tests/test_design.py` -- Taxi Signal colour and car-mark assertions → Graphite & Lime tokens and the new header.

## Tasks & Acceptance

**Execution:**
- [x] `rentals/views/` -- move views into `tourist.py`, re-export in `__init__.py` -- room for office views
- [x] `rentals/static/rentals/site.css` -- Graphite & Lime tokens and component rules -- the new look
- [x] `rentals/templates/rentals/base.html` -- line car icon, fonts -- the new header
- [x] `rentals/tests/test_design.py` -- new tokens and header -- proves the base design

**Acceptance Criteria:**
- Given the dev server, when Saeed opens search, car list, booking and confirmation on a phone, then they match row A of the style canvas.
- Given the test suite, when it runs, then all tests pass.

## Implementation Notes

- Fonts self-hosted (Inter 400–700, Space Grotesk 500–700, latin woff2, OFL licences beside them); `--mono` removed, `--display` added for h1, wordmark and car-card titles.
- `--on-primary` flipped from graphite to white; every use checked (only on graphite buttons).
- Kept v1 sizes (car-card title 19px, `--rounded-sm` 4px) to avoid layout change; DESIGN.md lists h2 18px and only `rounded.md`.
- Checked in the browser at 375px: car list (unavailable card), booking form; fonts load from /static.
- 79 tests pass (one new: fonts are self-hosted).

## Plan Change Log

## Review Triage Log

- Quick review (1 lens), 5 findings. Fixed: car-card title uses Space Grotesk; test guards "lime never a text colour"; font test reads the real `url()` values from site.css. Deferred: 19px vs 18px and `rounded-sm` (v1 sizes kept, layout unchanged). Rejected: header test slicing (fine as is).
## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
