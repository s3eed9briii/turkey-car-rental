---
title: 'Every page uses the Taxi Signal base design'
type: feature
ticket: '3'
created: '2026-11-28'
status: built
baseline_revision: 'ae9d95da44081d324c2678518d02718384ab62b1'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-v1/ux-turkey-car-rental/DESIGN.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The car list is browser-default text, so the Taxi Signal design Saeed approved is not visible anywhere and every later screen would have to invent its own look.

**Approach:** Add one shared stylesheet holding DESIGN.md's tokens as CSS custom properties plus the base rules (page, type, header, wordmark, static pixel car mark, focus ring, primary and disabled buttons, label and card shell), and one base template every tourist page extends. Move the car list onto it.

## Boundaries & Constraints

**Always:** values come from DESIGN.md's frontmatter by name (spines win over the mockup); light mode only; system font stacks, no web fonts; plain CSS in one file served by Django's static files; the pixel car mark is static and `aria-hidden`; the wordmark text is "Istanbul Car Rental" and links to `/`; phone first, with the laptop header and content width from DESIGN.md at 768px and up; `lang="en"` and a viewport meta tag.

**Never:** no JavaScript, no CSS framework or build step, no new Python dependencies; no prices, price block, terms list styling beyond plain lines, photo slots, status dot, unavailable card, forms or checkmark stamp (stories 4–8); no change to models, migrations or URLs; no animation of any kind.

</frozen-after-approval>

## Code Map

- `rentals/templates/rentals/car_list.html` -- standalone HTML today; becomes `{% extends "rentals/base.html" %}` with a `content` block. Keep its current car names and four term lines.
- `rentals/templates/rentals/base.html` -- new: doctype, `lang="en"`, viewport, `<title>{% block title %}`, `{% load static %}` link to `rentals/site.css`, header, `<main>` with `{% block content %}`.
- `rentals/static/rentals/site.css` -- new. Tokens from DESIGN.md frontmatter `colors`, `typography`, `rounded`, `spacing`; component rules for `header`, `wordmark`, `pixel-car-mark`, `button-primary`, `button-disabled`, `focus-ring`, `tag`, label style, `car-card` shell (surface, 1px line border, `rounded.md`, `card-padding`), stacked cards with `card-gap`.
- Mockup `ux-turkey-car-rental/mockups/key-screens-taxi-signal.html` lines 76–87 -- the `.top`, `.wm` and `.carmark` box-shadow pixel grid to reuse (graphite body, two yellow windows); lines 101–103 -- button and focus rules. Not the mockup's grey page frame (`body{background:#ECECE8}`); the real page background is `colors.background`.
- `carrental/settings.py` -- `STATIC_URL = 'static/'` and `django.contrib.staticfiles` already present; no change needed.
- `rentals/tests.py` -- add tests; keep the 5 existing ones.

## Tasks & Acceptance

**Execution:**
- [ ] `rentals/static/rentals/site.css` -- tokens and base rules as in the Code Map, with short comments naming each DESIGN.md section -- one source of the look
- [ ] `rentals/templates/rentals/base.html` -- shared page shell with header (pixel car mark + wordmark link) -- every tourist page gets the same frame
- [ ] `rentals/templates/rentals/car_list.html` -- extend the base; wrap each car in the card shell; spec line in muted meta text; one `<h1>` -- the car list shows the design
- [ ] `rentals/tests.py` -- tests: car list uses `base.html`; header has the wordmark linking to `/` and an `aria-hidden` car mark; the stylesheet link resolves to a file Django's finders locate; the stylesheet defines the Taxi Signal tokens (`#F4C400`, `#1D1F22`, `#F8F7F3`) -- proves the base is wired

**Acceptance Criteria:**
- Given the dev server runs, when Saeed opens `/` on a phone-width window, then he sees the off-white page, the header with the pixel car and "Istanbul Car Rental", graphite system-font text and white car cards with thin rules, matching the mockup's header, colours and type.
- Given a laptop-width window (768px and wider), when he opens `/`, then the header uses the laptop padding and the content is centred within the laptop content width.
- Given keyboard use, when he tabs to the wordmark link, then a 2px graphite focus ring shows.

## Implementation Notes
- Implemented directly in the parent session (coding subagent unavailable under the usage limit).
- Checked in the browser at 375px and 1280px: header with pixel car and wordmark, off-white page, white cards with thin rules; cards stack on phone and sit in a grid on laptop; Tab shows the graphite focus ring on the wordmark.
- Typography stays as literal sizes with a comment naming each DESIGN.md token: CSS has no composite font token, and every value matches DESIGN.md.

## Plan Change Log

## Review Triage Log

Pass 1 (quick): 0 high, 1 medium, 4 low, 0 false, 0 maybe-false. All patched; 9 tests pass and the page was rechecked at phone width.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| `.car-card .terms` had a top rule and padding that DESIGN.md does not define and the plan's Never list excludes; the 12px under the spec line existed only to space that rule | medium | patch | Real deviation, and story 6's price block would sit there with its own rules. Removed the rule; h2 and spec margins now match the mockup (0 and 3px 0 0); terms sit `--space-5` below. Grouped with the spec-spacing finding (same root cause). |
| Spacing scale, `card-min-laptop`, `field-gap`, `rule-width` and photo-backdrop colours not defined as tokens; layout used literals | low | patch | Real against the "by name" rule. Added the missing custom properties and used them in `main`, the tag and the laptop grid. Type sizes stay literal with token-name comments. |
| Focus ring selector covered only `a`, `button`, `input`, `select` | low | patch | DESIGN.md says every focusable element; changed to `:focus-visible`. |
| Colour test opens `finders.find()` without checking for `None`, so a missing file errors instead of failing | low | patch | Asserts the path first. |
| Header test matched exact markup strings and found the wordmark text anywhere, including the `<title>` | low | patch | Now one `assertContains(..., html=True)` on the whole link with the car mark and text inside. |

## Verification

**Commands:**
- `.venv\Scripts\python manage.py check` -- expected: no issues
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass
- `.venv\Scripts\python manage.py findstatic rentals/site.css` -- expected: finds the file

**Manual checks (if no CLI):**
- `runserver`, open `/` at phone width and laptop width: header, colours and type match the mockup's car list frame.
