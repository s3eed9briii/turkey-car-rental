---
type: epic
title: "Ready for launch"
parent: initiative-turkey-car-rental-marketplace
covers: [R23, R24]
after: [epic-bookings-under-control]
refined: true
status: done
risk: medium
---

# Ready for launch

## Description

Privacy notice, terms of use and contact page linked from every page; the site on its own domain over HTTPS on hosting that does not switch off, with daily backups, a tested restore and reliable email; v1's sample cars and test bookings removed.

## Outcome

The marketplace can open to the public once the launch-gate questions are answered.

## Done when

- Its requirements (R23, R24) work on the deployed site, checked end to end with the epics before it.
- All tests pass.

## Boundaries

- Belongs to other epics: Writing the legal content itself (lawyer, prd OQ-5 to OQ-10); features of earlier epics.

## References

- parent — _bmad-output/initiative-turkey-car-rental-marketplace/initiative-turkey-car-rental-marketplace.md, section Requirements
- prd — _bmad-output/initiative-turkey-car-rental-marketplace/prd-turkey-car-rental-marketplace/prd-turkey-car-rental-marketplace.md

## Notes

- Reminder (Saeed asked, 2026-11-29): before launch, check the EU server's MySQL is 8.4 or newer (`SELECT VERSION();` in a MySQL console). Django 6.1 needs it. If lower, ask PythonAnywhere support to upgrade; if they can't, Saeed chooses the Postgres add-on or the US system (architecture AD-12).
