---
title: 'An office adds photos to a car'
type: feature
ticket: '3'
created: '2026-11-29'
status: done
baseline_revision: 'a45f907'
route: full
route_source: auto
risk: medium
review: quick
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-turkey-car-rental-marketplace/architecture-marketplace/architecture-marketplace.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Tourists see a grey box instead of the car.

**Approach:** `CarPhoto(car, image, position)` and `photos.py` (AD-11): JPEG, PNG or WebP up to 5 MB, turned upright, resized to at most 1600 px wide with Pillow 13.0.0, saved as JPEG at `cars/<car id>/<random>.jpg` under `MEDIA_ROOT`. On a saved car's edit page the office adds (several at once), removes and moves photos first, up to 5. The tourist card shows the first photo with alt text "[car name], photo 1".

## Boundaries & Constraints

**Always:** AD-4 (car and photo fetched through request.office), AD-11, EXPERIENCE copy ("Add photos (1–5)", "Use a JPG, PNG or WebP under 5 MB."); changes only by POST.

**Never:** no photo for an unsaved car; Pillow is the only new dependency (decided in the architecture).

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**
- [x] `requirements.txt`, settings `MEDIA_URL`/`MEDIA_ROOT`, dev media URLs, `.gitignore`
- [x] `models.py` + migration -- CarPhoto
- [x] `photos.py` -- save_photo, remove_photo, make_first
- [x] `views/office.py`, `office_urls.py`, `car_form.html` -- photo section
- [x] `car_card_body.html` -- first photo
- [x] tests

**Acceptance Criteria:**
- Given a 2400×1200 PNG, when uploaded, then a 1600×800 JPEG is stored under cars/<id>/.
- Given a PDF, a GIF, a file over 5 MB or a 6th photo, then it is refused with the EXPERIENCE copy.
- Given photos, then the first one shows on the tourist card with alt text.

## Implementation Notes

- Upload check order: size, then format from the file's own header (not its name or content type), then pixel count (refuses image bombs over 40 MP), then decode.
- The car row is locked while counting, so two uploads at once can't make a 6th photo; the slow resize runs before the lock.
- Removing a photo deletes the file after commit; positions close the gap.
- `MEDIA_ROOT` defaults to `media/` (ignored by git) and can be set with `DJANGO_MEDIA_ROOT`; production needs a PythonAnywhere static mapping for `/media/` (epic 5).
- A car with no photos is still listed, with the grey box. R5 asks for 1–5 photos; whether to hide photo-less cars is left to Saeed.
- Car card: permit number kept on one line.

## Plan Change Log

## Review Triage Log

- Quick review (1 lens, after commit 4418974), 4 findings, all fixed in the story 2.4 commit: never decode more uploads than the car has room for (extra files named in an error); pixel limit 25 MP; a file is deleted if its row can't be saved; remove and make-first lock the car row; transparent images get a white background. Tests for each.

## Verification

**Commands:**
- `.venv\Scripts\python manage.py test rentals` -- expected: all tests pass (171)
