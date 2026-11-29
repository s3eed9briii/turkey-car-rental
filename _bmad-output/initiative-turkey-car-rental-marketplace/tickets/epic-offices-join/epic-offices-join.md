---
type: epic
title: "Offices join the marketplace"
parent: initiative-turkey-car-rental-marketplace
covers: [R1, R2, R3, R4, R21]
sources:
  - _bmad-output/initiative-turkey-car-rental-marketplace/initiative-turkey-car-rental-marketplace.md
companions:
  - _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md
  - _bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/DESIGN.md
  - _bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/EXPERIENCE.md
after: []
refined: true
status: done
risk: medium
---

# Offices join the marketplace

## Description

An office applies with its business details and permit number; the owner approves, rejects or suspends it; approval creates the office's one user, who sets a password and logs in to see only their own office's pages; the owner sees all offices with status and permit number. As the first epic it also carries the platform baseline: the Graphite & Lime restyle, the views package and the email module the later epics reuse.

## Outcome

Rental offices can join and the owner decides who sells.

## Requirements

- R1 (parent R1): An office can apply with business name, address, phone, email and rental permit number; the application is stored as "applied" and the owner is emailed.
- R2 (parent R2): The owner can approve or reject an applied office; approval creates the office's one office user from the application email and emails a set-password link; rejection emails the office and allows no login.
- R3 (parent R3): The owner can suspend an approved office; its listings leave the tourist site at once, its user cannot add cars, and its confirmed bookings stay valid and visible.
- R4 (parent R4): An office user can log in and out with email and password and reaches only their own office's pages; the owner resets forgotten passwords.
- R5 (parent R21): The owner can see all offices with their status and permit number.

## Constraints

The initiative's constraints bind this epic, above all: office pages scoped to their office (architecture AD-4), Django auth roles and the set-password link (AD-5), owner actions as admin actions over services (AD-6), emails through `notifications.py` after commit and recorded (AD-10), status ownership and transitions (AD-14), Graphite & Lime look (DESIGN.md).

## Done when

- An office applies, the owner is emailed, approves it in the admin, the office sets a password, logs in and sees only its own (empty) home page.
- A rejected office cannot log in; a suspended one sees its bookings read-only; reinstating it needs no new user.
- Tourist and office pages use Graphite & Lime.
- All tests pass.

## Boundaries

- Belongs to other epics: cars, photos and blocked dates (epic-offices-list-cars); booking behaviour (epic-tourists-book-across-offices).
- Must not change: v1 tourist behaviour; only its look changes.

## References

- parent — _bmad-output/initiative-turkey-car-rental-marketplace/initiative-turkey-car-rental-marketplace.md, section Requirements
- architecture — _bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md, AD-4, AD-5, AD-6, AD-10, AD-14
- design — _bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/DESIGN.md
- experience — _bmad-output/initiative-turkey-car-rental-marketplace/ux-marketplace/EXPERIENCE.md, Information Architecture, Voice and Tone, Key Flows

## Notes

- Decision (2026-11-29): refined from the initiative's lines alone; architecture and UX settle what the stories need.
- Decision (2026-11-29): the first story is the platform baseline (restyle and views package); the tracer bullet is story 2, an office applies and the owner sees it in the admin.
