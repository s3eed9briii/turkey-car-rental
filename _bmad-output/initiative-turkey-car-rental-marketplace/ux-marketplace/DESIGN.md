---
name: Turkey Car Rental Marketplace
description: Graphite & Lime. Calm, modern, technical look for tourist and office pages; owner uses the default Django admin.
status: final
created: "2026-11-29"
updated: "2026-11-29"
sources:
  - ../initiative-turkey-car-rental-marketplace.md
colors:
  background: '#F5F6F4'      # page canvas
  surface: '#FFFFFF'         # cards, panels, inputs, header
  text: '#1E2226'            # body ink
  text-muted: '#5A6168'      # labels, hints, USD lines, input borders
  line: '#DADDD9'            # 1px rules and card borders
  primary: '#23272B'         # buttons; white text on it
  on-primary: '#FFFFFF'
  accent: '#B5D334'          # header bottom rule, small highlights; graphite text on it, never text colour
  success: '#2E6B3A'         # "Available", saved messages
  success-tint: '#E8F0E2'
  danger: '#B3261E'          # errors, "Not available for these dates"
  unavailable: '#ECEDEA'     # greyed car card
  unavailable-border: '#8A9097'
  disabled: '#DADDD9'
typography:
  heading:
    fontFamily: '"Space Grotesk", Inter, system-ui, sans-serif'
    fontWeight: '700'
    sizes: { h1: 22px, h2: 18px }
  body:
    fontFamily: 'Inter, system-ui, sans-serif'
    fontSize: 16px
    lineHeight: '1.45'
  small:
    fontSize: 13px
  label:
    fontFamily: 'Inter, system-ui, sans-serif'
    fontSize: 11px
    letterSpacing: 0.1em
    textTransform: uppercase
  amount:
    fontSize: 17px
    fontWeight: '700'
rounded:
  md: 6px
spacing:
  gutter-phone: 16px
  gutter-laptop: 40px
  card-padding: 14px
  gap: 12px
  content-max-laptop: 1080px
components:
  header: { background: '{colors.surface}', border-bottom: '3px solid {colors.accent}', mark: 'line car icon in {colors.primary}' }
  button-primary: { background: '{colors.primary}', foreground: '{colors.on-primary}', radius: '{rounded.md}', padding: 14px, weight: '600' }
  button-secondary: { background: '{colors.surface}', foreground: '{colors.text}', border: '1px solid {colors.text-muted}', radius: '{rounded.md}' }
  button-disabled: { background: '{colors.disabled}', foreground: '{colors.text-muted}' }
  input: { background: '{colors.surface}', border: '1px solid {colors.text-muted}', radius: '{rounded.md}', padding: 12px, fontSize: 16px }
  card: { background: '{colors.surface}', border: '1px solid {colors.line}', radius: '{rounded.md}' }
  card-unavailable: { background: '{colors.unavailable}', border: '1px dashed {colors.unavailable-border}' }
  status-tag: { applied: '{colors.text-muted}', approved: '{colors.success}', suspended: '{colors.danger}', confirmed: '{colors.success}', cancelled: '{colors.text-muted}' }
  page-message-success: { background: '{colors.success-tint}', border-left: '3px solid {colors.success}' }
  page-message-error: { background: '{colors.surface}', border-left: '3px solid {colors.danger}' }
---

# Turkey Car Rental Marketplace — Design

Reference mocks: row A of the [style canvas](https://claude.ai/artifact/LJrdNFxKqEDfw28YHXbNKq) (car list, booking page). This file wins over any mock.

## Brand & Style

Calm, modern, technical. Graphite and white do the work; lime is a thin signal (header rule, small tags), never a fill behind text. Clear, trustworthy, easy to read on a phone. Replaces v1's Taxi Signal everywhere tourists and offices look. Nothing animates except the existing one-time confirmation check mark.

## Colors

Graphite `{colors.primary}` for all buttons with white text. Lime `{colors.accent}` only as the header's bottom rule and small highlight tags with graphite text. Green means available or saved; red means not available or an error, always with words.

Contrast (WCAG AA, computed): text on background 14.8:1; muted on surface 6.3:1 and on background 5.8:1; white on graphite 15.0:1; red on unavailable card 5.6:1; graphite on lime 8.8:1; green on white 6.4:1; disabled label 4.6:1.

## Typography

Plus Jakarta Sans everywhere (Saeed's choice, 2026-11-29, replacing Space Grotesk and Inter): bold 700–800 for headings, 400 for text; self-hosted with the Turkish letters. Body 16px (no zoom on phone inputs); small text 13px; uppercase labels 11px with letter spacing. Prices in bold.

## Layout & Spacing

Phone: one column, 16px gutters. Laptop: content centred up to 1080px, 40px gutters; car cards in a grid (min 280px); office tables full width. Forms stay one column, max 480px.

## Elevation & Depth

Flat. Borders and white cards on the light grey page; no shadows.

## Shapes

6px corners on cards, buttons, inputs and photos.

## Components

- **Header:** white, the Rota logo (Saeed's choice, 2026-11-29: "r", a lime steering wheel as the "o", "ta"; favicon = the wheel on a graphite tile), 3px lime bottom rule.
- **App layout (Saeed's choice, 2026-11-30, from a Figma community car-rental app):** light grey canvas, white cards with 20–24px corners, round 48px buttons, a top bar with back button, page name and the wheel tile; home = search pill, Brands row, Pick-up places row, Popular cars cards (name, photo, specs, price, Rent now / Details); car page = grey top panel with photos, spec boxes, price cards, location, price bar; Map = full screen with a car card at the bottom; icon tab bar with a lime dot.
- **Calendar:** date fields open Rota's own calendar (calendar.js): Monday first, past days greyed, chosen days graphite, the days between pickup and return lime-tinted; plain date fields without JavaScript.
- **Confirmation check:** a green circle whose tick draws itself once (0.45s), no pixel art; still with reduced motion. Office pages add "Office" and a Log out button at the right.
- **Car card (tourist):** photo, name, "Available", spec line with office name and permit number, price block (daily rate, total, ≈ USD), terms line, Reserve button.
- **Car card (unavailable):** greyed, dashed border, disabled Reserve, red "Not available for these dates".
- **Office table:** white card, one row per booking or car, 1px rules, status tag at the right; stacks into cards on phone.
- **Form:** label above each input, error in red under the field, one primary button.
- **Status tag:** small pill-free text label in its status colour with an icon-free word ("Approved", "Suspended", "Confirmed", "Cancelled").

## Do's and Don'ts

| Do | Don't |
| --- | --- |
| Graphite buttons with white text | Lime buttons or lime text |
| Lime only as the header rule and small tags | Lime backgrounds behind text |
| Colour plus words for every status | Colour alone |
| One primary button per screen | Two competing primary buttons |
| Restyle by changing tokens in `site.css` | Hard-coded colours in templates |
