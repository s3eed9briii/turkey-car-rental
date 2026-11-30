"""Car photos (architecture AD-11): checked, resized and saved as JPEG on disk.

An office adds 1-5 photos to a saved car from its edit page. Each upload must be a
JPEG, PNG or WebP under 5 MB; it is turned upright, resized to at most 1600 px wide
and saved as cars/<car id>/<random>.jpg under MEDIA_ROOT.
"""
import secrets
from io import BytesIO

from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Car, CarPhoto

MAX_PHOTOS = 5
MAX_BYTES = 5 * 1024 * 1024
MAX_WIDTH = 1600
MAX_PIXELS = 25_000_000  # refuse "image bombs" before decoding them (a 50 MP phone photo is too big)
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
WRONG_FILE = "Use a JPG, PNG or WebP under 5 MB."
TOO_MANY = f"A car can have at most {MAX_PHOTOS} photos."


class PhotoError(Exception):
    """An upload we refuse; the message is shown to the office."""


def _jpeg(upload):
    """The upload as resized JPEG bytes, or PhotoError."""
    if upload.size > MAX_BYTES:
        raise PhotoError(WRONG_FILE)
    try:
        with Image.open(upload) as image:
            if image.format not in ALLOWED_FORMATS:
                raise PhotoError(WRONG_FILE)
            if image.width * image.height > MAX_PIXELS:
                raise PhotoError(WRONG_FILE)
            image = ImageOps.exif_transpose(image)  # phone photos come out upright
            if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
                # Transparent areas become white, not black.
                image = image.convert("RGBA")
                background = Image.new("RGB", image.size, (255, 255, 255))
                background.paste(image, mask=image.getchannel("A"))
                image = background
            image = image.convert("RGB")
            if image.width > MAX_WIDTH:
                height = round(image.height * MAX_WIDTH / image.width)
                image = image.resize((MAX_WIDTH, height), Image.Resampling.LANCZOS)
            out = BytesIO()
            image.save(out, "JPEG", quality=85, optimize=True)
            return out.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        raise PhotoError(WRONG_FILE) from None


def save_photo(car, upload, credit=""):
    """Add one photo at the end of the car's photos; returns the CarPhoto."""
    data = _jpeg(upload)  # the slow part, outside the lock
    with transaction.atomic():
        car = Car.objects.select_for_update().get(pk=car.pk)  # two uploads can't make a 6th
        count = car.photos.count()
        if count >= MAX_PHOTOS:
            raise PhotoError(TOO_MANY)
        photo = CarPhoto(car=car, position=count + 1, credit=credit)
        # upload_to="cars/" adds the folder: the file lands at cars/<car id>/<random>.jpg
        photo.image.save(f"{car.pk}/{secrets.token_hex(8)}.jpg", ContentFile(data), save=False)
        try:
            photo.save()
        except Exception:
            photo.image.delete(save=False)  # no file without its row
            raise
    return photo


def room_left(car):
    """How many more photos this car may get."""
    return max(0, MAX_PHOTOS - car.photos.count())


def _renumber(car):
    for position, photo in enumerate(car.photos.all(), start=1):
        if photo.position != position:
            photo.position = position
            photo.save(update_fields=["position"])


def remove_photo(photo):
    """Delete a photo and its file; the others close the gap."""
    with transaction.atomic():
        car = Car.objects.select_for_update().get(pk=photo.car_id)  # one renumbering at a time
        photo.delete()
        _renumber(car)
        transaction.on_commit(lambda: photo.image.delete(save=False))


def make_first(photo):
    """Move a photo to the front: it becomes the one tourists see first."""
    with transaction.atomic():
        car = Car.objects.select_for_update().get(pk=photo.car_id)
        photo = car.photos.filter(pk=photo.pk).first()  # removed meanwhile: nothing to do
        if photo is None:
            return
        photo.position = 0
        photo.save(update_fields=["position"])
        _renumber(car)
