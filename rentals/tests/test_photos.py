"""Epic 2 story 3: an office adds photos to a car (R5, R6, AD-11)."""
import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from rentals import photos
from rentals.models import Car, CarPhoto
from rentals.samples import create_sample_office

from .helpers import car_list_url
from .test_office_login import office_with_user

MEDIA = tempfile.mkdtemp(prefix="test-media-")


def image_file(name="car.png", size=(2400, 1200), fmt="PNG"):
    out = BytesIO()
    Image.new("RGB", size, (200, 30, 30)).save(out, fmt)
    return SimpleUploadedFile(name, out.getvalue(), content_type=f"image/{fmt.lower()}")


@override_settings(MEDIA_ROOT=MEDIA)
class PhotoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.office = office_with_user()
        self.car = Car.objects.create(office=self.office, name="Opel Corsa", transmission="Manual", seats=5,
                                      daily_rate_try=1300, deposit_try=4000, fuel_policy="F",
                                      mileage_limit="U", included="I")
        self.client.force_login(self.office.user)
        self.add_url = reverse("office:photo_add", args=[self.car.pk])

    def test_big_png_is_stored_as_a_jpeg_at_most_1600_wide(self):
        response = self.client.post(self.add_url, {"photos": image_file()}, follow=True)
        self.assertContains(response, "Photo added.")
        photo = CarPhoto.objects.get()
        self.assertTrue(photo.image.name.startswith(f"cars/{self.car.pk}/"))
        self.assertTrue(photo.image.name.endswith(".jpg"))
        with Image.open(photo.image.path) as saved:
            self.assertEqual((saved.format, saved.width, saved.height), ("JPEG", 1600, 800))

    def test_wrong_type_and_too_big_files_are_refused(self):
        pdf = SimpleUploadedFile("menu.pdf", b"%PDF-1.4 not an image", content_type="application/pdf")
        gif = image_file("anim.gif", (10, 10), "GIF")
        for upload in (pdf, gif):
            response = self.client.post(self.add_url, {"photos": upload}, follow=True)
            self.assertContains(response, "Use a JPG, PNG or WebP under 5 MB.")
        with self.settings():
            original = photos.MAX_BYTES
            photos.MAX_BYTES = 10  # a "6 MB" file without making one
            try:
                response = self.client.post(self.add_url, {"photos": image_file()}, follow=True)
            finally:
                photos.MAX_BYTES = original
        self.assertContains(response, "Use a JPG, PNG or WebP under 5 MB.")
        self.assertFalse(CarPhoto.objects.exists())

    def test_a_sixth_photo_is_refused(self):
        for i in range(5):
            photos.save_photo(self.car, image_file(f"{i}.png", (50, 50)))
        response = self.client.post(self.add_url, {"photos": image_file("6.png", (50, 50))}, follow=True)
        self.assertContains(response, "A car can have at most 5 photos.")
        self.assertEqual(self.car.photos.count(), 5)
        self.assertNotContains(response, "Add photos (1–5)")  # upload form hidden when full

    def test_first_photo_shows_on_the_tourist_card_with_alt_text(self):
        photos.save_photo(self.car, image_file("a.png", (50, 50)))
        second = photos.save_photo(self.car, image_file("b.png", (50, 50)))
        self.client.post(reverse("office:photo_first", args=[self.car.pk, second.pk]))
        response = self.client.get(car_list_url())
        self.assertContains(response, f'src="{second.image.url}"')
        self.assertContains(response, 'alt="Opel Corsa, photo 1"')

    def test_remove_closes_the_gap_and_deletes_the_file(self):
        first = photos.save_photo(self.car, image_file("a.png", (50, 50)))
        second = photos.save_photo(self.car, image_file("b.png", (50, 50)))
        path = first.image.path
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("office:photo_remove", args=[self.car.pk, first.pk]))
        second.refresh_from_db()
        self.assertEqual(second.position, 1)
        import os
        self.assertFalse(os.path.exists(path))

    def test_another_offices_car_or_photo_is_404(self):
        other = create_sample_office(name="Galata Cars", email="g@example.com")
        other_car = other.cars.first()
        photo = photos.save_photo(other_car, image_file("x.png", (50, 50)))
        self.assertEqual(self.client.post(reverse("office:photo_add", args=[other_car.pk]),
                                          {"photos": image_file()}).status_code, 404)
        self.assertEqual(self.client.post(reverse("office:photo_remove", args=[self.car.pk, photo.pk])).status_code, 404)
        self.assertTrue(CarPhoto.objects.filter(pk=photo.pk).exists())

    def test_get_requests_change_nothing(self):
        photo = photos.save_photo(self.car, image_file("a.png", (50, 50)))
        self.client.get(reverse("office:photo_remove", args=[self.car.pk, photo.pk]))
        self.assertTrue(CarPhoto.objects.filter(pk=photo.pk).exists())


@override_settings(MEDIA_ROOT=MEDIA)
class PhotoReviewTests(TestCase):
    """Story 2.3 review: no decoding past the limit, transparency, no orphan files."""

    def setUp(self):
        self.office = office_with_user()
        self.car = Car.objects.create(office=self.office, name="Opel Corsa", transmission="Manual", seats=5,
                                      daily_rate_try=1300, deposit_try=4000, fuel_policy="F",
                                      mileage_limit="U", included="I")
        self.client.force_login(self.office.user)

    def test_extra_files_are_not_even_opened(self):
        from unittest import mock
        for i in range(4):
            photos.save_photo(self.car, image_file(f"{i}.png", (20, 20)))
        uploads = [image_file(f"n{i}.png", (20, 20)) for i in range(3)]
        with mock.patch("rentals.photos._jpeg", wraps=photos._jpeg) as decode:
            response = self.client.post(reverse("office:photo_add", args=[self.car.pk]), {"photos": uploads},
                                        follow=True)
        self.assertEqual(decode.call_count, 1)
        self.assertEqual(self.car.photos.count(), 5)
        self.assertContains(response, "Not added: n1.png, n2.png.")

    def test_transparent_png_gets_a_white_background(self):
        out = BytesIO()
        Image.new("RGBA", (20, 20), (0, 0, 0, 0)).save(out, "PNG")
        photo = photos.save_photo(self.car, SimpleUploadedFile("t.png", out.getvalue()))
        with Image.open(photo.image.path) as saved:
            self.assertGreater(saved.getpixel((10, 10))[0], 240)

    def test_file_is_deleted_if_the_row_cannot_be_saved(self):
        import os
        from unittest import mock
        before = set()
        folder = os.path.join(MEDIA, "cars", str(self.car.pk))
        if os.path.isdir(folder):
            before = set(os.listdir(folder))
        with mock.patch.object(CarPhoto, "save", side_effect=RuntimeError("db down")), \
                self.assertRaises(RuntimeError):
            photos.save_photo(self.car, image_file("x.png", (20, 20)))
        after = set(os.listdir(folder)) if os.path.isdir(folder) else set()
        self.assertEqual(after, before)

    def test_a_full_car_decodes_nothing(self):
        from unittest import mock
        for i in range(5):
            photos.save_photo(self.car, image_file(f"{i}.png", (20, 20)))
        with mock.patch("rentals.photos._jpeg") as decode:
            self.client.post(reverse("office:photo_add", args=[self.car.pk]), {"photos": image_file("x.png", (20, 20))})
        decode.assert_not_called()


@override_settings(MEDIA_ROOT=MEDIA)
class BookingPagePhotoTests(TestCase):
    """Epic 3 story 3: the booking page shows every photo and the office (R10)."""

    def test_three_photos_and_the_office_line(self):
        # Dates far ahead, so no pinned "today" is needed.
        office = create_sample_office(cars=[("Opel Corsa", "Manual", 5, 1300, 4000, "F", "U", "I")])
        car = office.cars.get()
        for i in range(3):
            photos.save_photo(car, image_file(f"{i}.png", (40, 30)))
        page = self.client.get(reverse("reserve", args=[car.pk]) + "?pickup_date=2030-01-10&return_date=2030-01-12")
        for n in (1, 2, 3):
            self.assertContains(page, f'alt="Opel Corsa, photo {n}"')
        self.assertContains(page, "Bosphorus Rent · <span class=\"nowrap\">Permit TR-34-0001</span>")


class PlaceholderCarTests(TestCase):
    def test_a_car_without_photos_shows_the_grey_car(self):
        create_sample_office(cars=[("Opel Corsa", "Manual", 5, 1300, 4000, "F", "U", "I")])
        page = self.client.get(reverse("car_list") + "?pickup_date=2030-01-10&return_date=2030-01-12")
        self.assertContains(page, 'class="placeholder-car"')
