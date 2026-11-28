---
name: Turkey Car Rental v1
description: English-language car rental site for tourists in Istanbul. Taxi Signal palette on Blueprint-style thin rules; light mode only; Django server-rendered templates, no UI kit.
status: final
created: "2026-11-28"
updated: "2026-11-28"
sources:
  - ../prd-light-turkey-car-rental/prd-light-turkey-car-rental.md
colors:
  # Taxi Signal, lifted unchanged from mockups/key-screens-taxi-signal.html. Light mode only (no dark mode by decision).
  primary: '#F4C400'            # taxi yellow: Search / Reserve buttons and small tags only
  on-primary: '#1D1F22'         # graphite: text on yellow, 1px outline on every yellow shape, pixel car mark, focus ring
  background: '#F8F7F3'         # off-white page canvas
  surface: '#FFFFFF'            # cards, inputs, confirmation panel
  text: '#1F2226'               # primary ink
  text-muted: '#565B61'         # labels, hints, specs, USD lines, input borders, unavailable dashed border
  line: '#D8D8D2'               # thin 1px decorative rules only, never a control edge
  success: '#2B6A3F'            # "Available", status dot, checkmark stamp
  success-tint: '#E5EFE6'       # stamp box and success page message fill
  danger: '#B3261E'             # "Not available for these dates", field errors, error page message rule
  surface-unavailable: '#EEEEEA' # greyed car card
  disabled: '#E0E0DB'           # disabled button fill and border
  disabled-text: '#6A6E72'      # disabled button label
  photo-backdrop-top: '#FBFBF9' # placeholder photo slot sweep, top
  photo-backdrop-mid: '#F2F2EF'
  photo-backdrop-floor: '#E9E9E5'
  photo-backdrop-bottom: '#E4E4DF'
typography:
  # Two stacks: system sans for reading, system monospace for labels, buttons, tags and numbers.
  wordmark:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 16px
    fontWeight: '700'
    letterSpacing: 0.01em
  heading:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 22px
    fontWeight: '700'
    lineHeight: '1.25'
  card-title:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 19px
    fontWeight: '700'
    lineHeight: '1.2'
  body:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.45'
  body-strong:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 16px
    fontWeight: '700'
    lineHeight: '1.45'
  lead:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 15px
    fontWeight: '400'
    lineHeight: '1.45'
  message:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 14.5px
    fontWeight: '400'
    lineHeight: '1.45'
  meta:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 13.5px
    fontWeight: '400'
    lineHeight: '1.45'
  status:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 13.5px
    fontWeight: '600'
  small:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 13px
    fontWeight: '400'
    lineHeight: '1.45'
  unavailable:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 14px
    fontWeight: '700'
  label:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 10.5px
    fontWeight: '500'
    letterSpacing: 0.12em
  tag:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 10.5px
    fontWeight: '700'
    letterSpacing: 0.1em
  button:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 14px
    fontWeight: '700'
    letterSpacing: 0.14em
  link-caps:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 11px
    fontWeight: '400'
    letterSpacing: 0.1em
  amount:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 17px
    fontWeight: '700'
  amount-total:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 16px
    fontWeight: '700'
  amount-unit:
    fontFamily: 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 12px
    fontWeight: '500'
rounded:
  sm: 2px    # tags, stamp box, page messages, Change dates control
  md: 3px    # inputs, buttons, cards, photo slots, confirmation panel
spacing:
  '1': 2px
  '2': 4px
  '3': 6px
  '4': 8px
  '5': 12px
  '6': 16px
  '7': 20px
  '8': 28px
  '9': 40px
  gutter-phone: 16px
  gutter-laptop: 40px
  card-padding: 16px
  card-gap: 14px
  field-gap: 16px
  content-max-laptop: 1080px
  card-min-laptop: 280px
  rule-width: 1px
components:
  header:
    background: '{colors.background}'
    border-bottom: '1px solid {colors.line}'
    padding: '14px {spacing.gutter-phone}'
    padding-laptop: '16px {spacing.gutter-laptop}'
    gap: 10px
  wordmark:
    typography: '{typography.wordmark}'
    color: '{colors.text}'
  pixel-car-mark:
    size: 18px x 10px
    pixel: 2px
    body: '{colors.on-primary}'
    windows: '{colors.primary}'
    motion: none
  date-field:
    background: '{colors.surface}'
    foreground: '{colors.text}'
    border: '1px solid {colors.text-muted}'
    radius: '{rounded.md}'
    padding: '{spacing.5}'
    typography: '{typography.body}'
    label: '{typography.label}'
  city-select:
    background: '{colors.surface}'
    foreground: '{colors.text}'
    border: '1px solid {colors.text-muted}'
    radius: '{rounded.md}'
    padding: '{spacing.5}'
    chevron: '5px CSS-drawn chevron in {colors.text}, 18px from the right edge'
    typography: '{typography.body}'
    hint: '{typography.small}'
    hint-color: '{colors.text-muted}'
  text-input:
    background: '{colors.surface}'
    foreground: '{colors.text}'
    border: '1px solid {colors.text-muted}'
    border-error: '1px solid {colors.danger}'
    radius: '{rounded.md}'
    padding: '{spacing.5}'
    typography: '{typography.body}'
    label: '{typography.label}'
  button-primary:
    background: '{colors.primary}'
    foreground: '{colors.on-primary}'
    border: '1px solid {colors.on-primary}'
    radius: '{rounded.md}'
    padding: 14px
    width: 100%
    typography: '{typography.button}'
    text-transform: uppercase
  button-disabled:
    background: '{colors.disabled}'
    foreground: '{colors.disabled-text}'
    border: '1px solid {colors.disabled}'
    radius: '{rounded.md}'
    typography: '{typography.button}'
  focus-ring:
    outline: '2px solid {colors.on-primary}'
    offset: 2px
  tag:
    background: '{colors.primary}'
    foreground: '{colors.on-primary}'
    border: '1px solid {colors.on-primary}'
    radius: '{rounded.sm}'
    padding: '{spacing.1} {spacing.3}'
    typography: '{typography.tag}'
  change-dates-link:
    background: '{colors.surface}'
    foreground: '{colors.text}'
    border: '1px solid {colors.text-muted}'
    radius: '{rounded.sm}'
    padding: '{spacing.3} 10px'
    typography: '{typography.link-caps}'
  date-summary:
    border-bottom: '1px solid {colors.line}'
    label: '{typography.label}'
    dates: '{typography.body-strong}'
  car-card:
    background: '{colors.surface}'
    border: '1px solid {colors.line}'
    radius: '{rounded.md}'
    padding: '{spacing.card-padding}'
    title: '{typography.card-title}'
    spec: '{typography.meta}'
  car-card-unavailable:
    background: '{colors.surface-unavailable}'
    border: '1px dashed {colors.text-muted}'
    radius: '{rounded.md}'
    message-color: '{colors.danger}'
    message: '{typography.unavailable}'
  photo-slot:
    aspect-ratio: 16/9
    width: full card width (bleeds over card padding)
    radius: '{rounded.md} {rounded.md} 0 0'
    border-bottom: '1px solid {colors.line}'
    placeholder: 'linear-gradient(180deg, {colors.photo-backdrop-top} 0%, {colors.photo-backdrop-mid} 58%, {colors.photo-backdrop-floor} 74%, {colors.photo-backdrop-bottom} 100%)'
    unavailable-filter: 'grayscale(1); opacity: .55'
  photo-slot-small:
    aspect-ratio: 16/9
    width: 160px
    border: '1px solid {colors.line}'
    radius: '{rounded.md}'
  terms-list:
    label: '{typography.label}'
    term: '{colors.text-muted}'
    value-weight: '600'
    typography: '{typography.meta}'
  price-block:
    border-top: '1px solid {colors.line}'
    border-bottom: '1px solid {colors.line}'
    divider: '1px solid {colors.line}'
    label: '{typography.label}'
    amount: '{typography.amount}'
    unit: '{typography.amount-unit}'
    usd: '{typography.small}'
    usd-color: '{colors.text-muted}'
  usd-note:
    typography: '{typography.small}'
    color: '{colors.text-muted}'
  status-dot:
    size: 8px x 8px
    pixel: 2px
    color: '{colors.success}'
    label: '{typography.status}'
    motion: none
  field-error:
    color: '{colors.danger}'
    typography: '{typography.small}'
  page-message-success:
    background: '{colors.success-tint}'
    foreground: '{colors.text}'
    border-left: '3px solid {colors.success}'
    radius: '{rounded.sm}'
    padding: '{spacing.5}'
    typography: '{typography.message}'
  page-message-error:
    background: '{colors.surface}'
    foreground: '{colors.text}'
    border-left: '3px solid {colors.danger}'
    radius: '{rounded.sm}'
    padding: '{spacing.5}'
    typography: '{typography.message}'
  confirmation-details:
    background: '{colors.surface}'
    border: '1px solid {colors.line}'
    radius: '{rounded.md}'
    padding: '22px {spacing.6}'
    row-rule: '1px solid {colors.line}'
    label: '{typography.label}'
    value-weight: '600'
    total: '{typography.amount-total}'
  checkmark-stamp:
    box: 44px
    box-background: '{colors.success-tint}'
    box-border: '1px solid {colors.success}'
    box-radius: '{rounded.sm}'
    mark: 28px x 24px
    pixel: 4px
    color: '{colors.success}'
    motion: 'once, 0.4s, 3 stepped frames (scale 2.2 → 1.6 → 0.85 → 1)'
---

# Turkey Car Rental v1 — Design Spine

Visual reference: [`mockups/key-screens-taxi-signal.html`](mockups/key-screens-taxi-signal.html) (search, car list and confirmation on a phone; car list on a laptop). This spine wins on any conflict with that mock or any other mock.

## Brand & Style

A calm, modern tech product with an industrial, car-focused look. It should feel friendly and trustworthy to a tourist who doesn't speak Turkish and is booking from a phone. The car-workshop character comes from technical details, not decoration: thin 1px rules, small uppercase monospace labels ("DAILY RATE", "TERMS"), near-square corners, and a few pixel-style touches. It is a modern app, not a drawing: no grid paper.

What it is not: not dark, not crowded, and not a retro game. The pixel touches are small and few: a static car mark by the wordmark, a static dot beside "Available", and one checkmark stamp on the confirmation page. Nothing else moves.

Taxi yellow is used sparingly, only where the tourist acts (Search and Reserve buttons) and on a few small tags. Everything else is graphite and grey on off-white, so the page stays calm and the next step is easy to find.

[ASSUMPTION: the wordmark text is "Istanbul Car Rental", as set in the accepted mock; the product has no logo or final name yet.]

## Colors

Taxi Signal, chosen by Saeed. Bosphorus Blue and every earlier palette were rejected. Light mode only, by decision.

- **Taxi yellow `{colors.primary}` (#F4C400)** marks action: the Search and Reserve buttons and small tags such as the "2 days" count. Never a background for a section, never decoration. Against white it is only 1.65:1, so every yellow shape carries a 1px graphite outline.
- **Graphite `{colors.on-primary}` (#1D1F22)** is the text on yellow, the 1px outline on yellow shapes, the pixel car mark and the focus ring.
- **Off-white `{colors.background}` (#F8F7F3)** is the page canvas; **white `{colors.surface}`** holds cards, inputs and the confirmation panel.
- **Ink `{colors.text}` (#1F2226)** for reading; **muted `{colors.text-muted}` (#565B61)** for labels, hints, specs, USD lines and input borders.
- **Rule `{colors.line}` (#D8D8D2)** is for thin decorative separators only. It never forms the edge of a control (inputs use `{colors.text-muted}`).
- **Green `{colors.success}` (#2B6A3F)** with **tint `{colors.success-tint}`** means "Available" and "saved".
- **Red `{colors.danger}` (#B3261E)** means "can't": "Not available for these dates", field errors and the error page message.
- **Greyed card `{colors.surface-unavailable}`** and **disabled `{colors.disabled}` / `{colors.disabled-text}`** carry the unavailable car and its disabled Reserve button.
- **Photo backdrop tones** (`{colors.photo-backdrop-top}` to `{colors.photo-backdrop-bottom}`) draw the grey studio sweep of a placeholder photo slot.

### Contrast (WCAG AA: 4.5:1 text, 3:1 large text and UI shapes)

| Pair | Ratio | Use |
|---|---|---|
| Graphite #1D1F22 on yellow #F4C400 | 10.02:1 | Button labels, yellow tags |
| 1px graphite outline #1D1F22 vs white #FFFFFF | 16.52:1 | Edge of yellow button/tag on cards |
| 1px graphite outline #1D1F22 vs off-white #F8F7F3 | 15.41:1 | Edge of yellow button on the page |
| Red #B3261E on greyed card #EEEEEA | 5.62:1 | "Not available for these dates" |
| Red #B3261E on white #FFFFFF | 6.54:1 | Field errors on the booking form |
| Red #B3261E on off-white #F8F7F3 | 6.10:1 | Field errors on the search page |
| Ink #1F2226 on off-white #F8F7F3 | 14.90:1 | Body text |
| Ink #1F2226 on white #FFFFFF | 15.97:1 | Card text |
| Ink #1F2226 on greyed card #EEEEEA | 13.73:1 | Unavailable card text |
| Muted #565B61 on off-white / white | 6.39:1 / 6.85:1 | Labels, hints |
| Muted #565B61 on greyed card #EEEEEA | 5.89:1 | Unavailable card labels, dashed border |
| Green #2B6A3F on white #FFFFFF | 6.49:1 | "Available" |
| Green #2B6A3F on tint #E5EFE6 | 5.51:1 | Stamp box border, mark |
| Ink #1F2226 on tint #E5EFE6 | 13.55:1 | Success page message |
| Input border #565B61 vs white | 6.85:1 | Control edge |
| Muted #565B61 on photo backdrop #E4E4DF | 5.31:1 | Any text over a placeholder slot |
| Disabled text #6A6E72 on #E0E0DB | 3.88:1 | Disabled button (exempt; reference only) |

## Typography

Two system stacks, no web fonts: a sans stack (`system-ui`, Segoe UI, Roboto, Helvetica Neue, Arial) for reading, and a monospace stack (`ui-monospace`, SF Mono, Menlo, Consolas, Liberation Mono) for the technical voice.

- **Monospace, uppercase, tracked:** `{typography.label}` for field and section labels, `{typography.tag}` for tags, `{typography.button}` for button labels, `{typography.link-caps}` for the Change dates control.
- **Monospace numbers:** `{typography.amount}` for prices on cards, `{typography.amount-total}` for the confirmation total, with `{typography.amount-unit}` for "TRY / day".
- **Sans:** `{typography.heading}` for the one page heading, `{typography.card-title}` for car names, `{typography.body}` for inputs and reading text (16px so phone browsers don't zoom on focus), `{typography.lead}`, `{typography.message}`, `{typography.meta}` for specs and terms, `{typography.small}` for hints, USD lines, the USD note and field errors.

One heading per page. No display sizes, no italics.

## Layout & Spacing

Scale (`{spacing.1}` to `{spacing.9}`): 2 / 4 / 6 / 8 / 12 / 16 / 20 / 28 / 40px, plus named tokens.

- **Phone (primary):** single column, `{spacing.gutter-phone}` side gutters, page body 20px top and 28px bottom. Fields stack with `{spacing.field-gap}`; the pickup and return dates sit side by side in two equal columns with a 12px gap. Cards stack with `{spacing.card-gap}`.
- **Laptop:** content centred at `{spacing.content-max-laptop}` with `{spacing.gutter-laptop}` gutters. Car cards sit side by side in an auto-fit grid, each at least `{spacing.card-min-laptop}` wide (three across at full width), aligned to the top.
- Thin 1px rules in `{colors.line}` separate groups (header, date summary, price block, confirmation rows). Section rules leave 20px above and below.

## Elevation & Depth

Flat. No shadows on cards, buttons or panels. Hierarchy comes from the white surface on the off-white canvas, the 1px rules and type weight. The only soft shadow is the floor shadow painted inside a placeholder photo slot, which is part of the illustration, not elevation.

## Shapes

Near-square, to read as a tool: `{rounded.md}` (3px) for inputs, buttons, cards, photo slots and the confirmation panel; `{rounded.sm}` (2px) for tags, the stamp box, page messages and the Change dates control. No pills, no circles. Photos follow the card's top corners. Pixel marks are square pixels on a grid, never smoothed.

## Components

- **Header** — `{components.header}`. Off-white band with a 1px rule below. Static pixel car mark, then the wordmark in `{typography.wordmark}`. Same on every page.
- **Pixel car mark** — `{components.pixel-car-mark}`. 18 × 10px from 2px square pixels on a 9 × 5 grid: roof, cabin with two taxi-yellow windows, body, two wheels, in graphite. Static. Decorative.
- **Date field** — `{components.date-field}`. Label above in `{typography.label}`; white box, 1px muted border, 12px padding, 16px text. Value shown as "Fri 4 Dec". Pickup and return side by side on phone.
- **City select** — `{components.city-select}`. Same box as the date field with a small drawn chevron; one option, Istanbul. Muted hint line below.
- **Text input** — `{components.text-input}`. Same box as the date field, used for name and email on the booking form. Border turns `{colors.danger}` when the field has an error.
- **Primary button** — `{components.button-primary}`. Full width, yellow fill, graphite label and 1px graphite outline, monospace uppercase, 14px padding. Labels: "Search cars", "Reserve".
- **Disabled button** — `{components.button-disabled}`. Grey fill and border, grey label, no outline, "not-allowed" cursor. Only on unavailable cards.
- **Focus ring** — `{components.focus-ring}`. 2px graphite outline, 2px offset, on every focusable element.
- **Tag** — `{components.tag}`. Small yellow label with graphite outline, e.g. "2 days".
- **Date summary** — `{components.date-summary}`. Top of the car list: label "Istanbul · Your dates", dates "Fri 4 Dec → Sun 6 Dec" in `{typography.body-strong}`, the days tag, and on laptop the Change dates control at the right. Rule below.
- **Change dates control** — `{components.change-dates-link}`. White, 1px muted border, monospace caps.
- **Car card (available)** — `{components.car-card}`. Photo slot on top, then name in `{typography.card-title}` with spec line ("Automatic · 5 seats") and the status dot with "Available" at the right; price block; terms list; Reserve button.
- **Car card (unavailable)** — `{components.car-card-unavailable}`. Greyed fill, dashed muted border, greyscale dimmed photo, no status dot, prices and terms still shown at full contrast, disabled Reserve, then "Not available for these dates" in red `{typography.unavailable}` below the button.
- **Photo slot** — `{components.photo-slot}`. 16:9, full card width, bleeding over the card padding, rounded top corners, 1px rule below. Placeholder: grey studio sweep with a soft floor shadow. Real photos: `object-fit: cover`. On unavailable cards the photo gets `grayscale(1)` at 0.55 opacity. Confirmation uses `{components.photo-slot-small}` (160px wide) above the details.
- **Terms list** — `{components.terms-list}`. "TERMS" label, then a two-column list: term in muted, value in 600 weight (Deposit, Fuel, Mileage, Included).
- **Price block** — `{components.price-block}`. Two columns between 1px rules, split by a 1px vertical rule: "DAILY RATE" with "1,450 TRY / day" and "≈ $42"; "TOTAL · 2 DAYS" with "2,900 TRY" and "≈ $85". TRY in `{typography.amount}`, USD below in muted `{typography.small}`.
- **USD note** — `{components.usd-note}`. "Prices in USD are approximate." in muted small text, under the date summary and wherever USD appears.
- **Status dot** — `{components.status-dot}`. 8 × 8px pixel dot (4 × 4 grid of 2px pixels, corners cut) in green, before the word "Available". Static, no blinking.
- **Inline field error** — `{components.field-error}`. [ASSUMPTION: red `{typography.small}` text directly under the field, 4px gap, with the field border in red; not mocked.]
- **Page message** — success: `{components.page-message-success}`, green tint with a 3px green left rule ("No payment needed now. We've saved your booking request."). Error: `{components.page-message-error}` [ASSUMPTION: white with a 3px red left rule, same shape as the success message; not mocked], used for "These dates aren't available" with its link.
- **Confirmation details** — `{components.confirmation-details}`. White panel: stamp row with the heading, lead line, small photo slot, then label/value rows split by 1px rules (label left in monospace caps, value right in 600 weight; total in `{typography.amount-total}`, e.g. "2,900 TRY · ≈ $85"), then the success page message. [ASSUMPTION: the Booking form's summary of car, dates and total reuses these rows without the stamp, photo or message.]
- **Pixel checkmark stamp** — `{components.checkmark-stamp}`. 44px box, green tint fill, 1px green border; inside, a 28 × 24px checkmark of 4px square pixels in green. Stamps in once in about 0.4s in three chunky stepped frames, then stays. Reduced motion: shown in its final frame.

## Do's and Don'ts

| Do | Don't |
|---|---|
| Yellow only on Search/Reserve buttons and small tags | Yellow backgrounds, banners or decoration |
| 1px graphite outline on every yellow shape | Yellow shape with no outline on white |
| Thin 1px rules and small uppercase monospace labels | Grid paper, heavy borders, shadows |
| Near-square corners (2–3px) | Pills, large radii, circles |
| Exactly three pixel touches: car mark, status dot, checkmark stamp | Pixel art elsewhere, a retro-game look, a loading animation |
| Stamp once on confirmation; final frame under reduced motion | Blinking dots, looping motion |
| Pair colour with words ("Available", "Not available for these dates") | Colour as the only signal |
| Photos from the same 3/4 front angle on a plain light background | Mixed angles, busy backgrounds, cartoon cars |
| Light mode only | A dark theme |
