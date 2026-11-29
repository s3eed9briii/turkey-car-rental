"""Epic 2 end to end (EXPERIENCE.md key flow "Mehmet adds a car"): add a car, add a
photo, block dates, see it on the tourist list, unblock, remove."""
import shutil
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from rentals.models import Block, Car

from .helpers import PinnedTodayMixin
from .test_office_cars import NEW_CAR
from .test_office_login import office_with_user
from .test_photos import image_file

MEDIA = tempfile.mkdtemp(prefix="test-media-")


@override_settings(MEDIA_ROOT=MEDIA)
class CarJourneyTests(PinnedTodayMixin, TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def tourist_list(self, pickup="2026-12-11", return_date="2026-12-13"):
        self.client.logout()
        page = self.client.get(f"{reverse('car_list')}?pickup_date={pickup}&return_date={return_date}")
        self.client.force_login(self.office.user)
        return page

    def test_add_photo_block_unblock_remove(self):
        self.office = office_with_user()
        self.client.force_login(self.office.user)

        # 1. Mehmet adds a car and a photo.
        self.client.post(reverse("office:car_add"), NEW_CAR)
        car = Car.objects.get()
        self.client.post(reverse("office:photo_add", args=[car.pk]), {"photos": image_file(size=(800, 600))})
        page = self.tourist_list()
        self.assertContains(page, "Opel Corsa")
        self.assertContains(page, 'alt="Opel Corsa, photo 1"')
        self.assertContains(page, "Permit TR-34-0001")
        self.assertNotContains(page, "Not available for these dates")

        # 2. He blocks Fri 11 – Sun 13 Dec for service: tourists see it unavailable.
        self.client.post(reverse("office:car_blocks", args=[car.pk]),
                         {"first_day": "2026-12-11", "last_day": "2026-12-13"})
        self.assertContains(self.tourist_list(), "Not available for these dates")

        # 3. Unblocks it: free again.
        block = Block.objects.get()
        self.client.post(reverse("office:block_remove", args=[car.pk, block.pk]))
        self.assertNotContains(self.tourist_list(), "Not available for these dates")

        # 4. Removes the car: gone for tourists, still listed (removed) for him.
        self.client.post(reverse("office:car_remove", args=[car.pk]))
        self.assertNotContains(self.tourist_list(), "Opel Corsa")
        self.assertContains(self.client.get(reverse("office:cars")), "Removed")


class EpicTwoSweepTests(PinnedTodayMixin, TestCase):
    """Story 2.6: fixes found by the epic review."""

    def setUp(self):
        super().setUp()
        from rentals.samples import create_sample_office
        self.office = create_sample_office()
        self.car = self.office.cars.first()

    def test_an_edit_cannot_bring_back_a_car_removed_meanwhile(self):
        from rentals import offices
        from rentals.forms import CarForm
        form = CarForm({**NEW_CAR}, instance=self.car)
        self.assertTrue(form.is_valid())
        offices.remove_car(self.car, by=Car.RemovedBy.OFFICE)  # while the form was open
        with self.assertRaises(offices.OfficeError):
            offices.save_car_edit(self.car, form)
        self.car.refresh_from_db()
        self.assertEqual((self.car.status, self.car.name), (Car.Status.REMOVED, "Toyota Corolla"))

    def test_blocks_cannot_change_once_the_office_is_paused(self):
        from rentals import booking, offices
        from .helpers import SAT_5, SUN_6
        block = booking.add_block(self.car, SAT_5, SUN_6)
        offices.suspend(self.office)
        with self.assertRaises(booking.BookingUnavailable):
            booking.add_block(self.car, SAT_5, SUN_6)
        with self.assertRaises(booking.BookingUnavailable):
            booking.remove_block(block)

    def test_car_list_needs_a_fixed_number_of_queries(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        url = f"{reverse('car_list')}?pickup_date=2026-12-11&return_date=2026-12-13"
        with CaptureQueriesContext(connection) as five_cars:
            self.client.get(url)
        from rentals.samples import create_sample_office
        create_sample_office(name="Galata Cars", email="g@example.com")
        with CaptureQueriesContext(connection) as ten_cars:
            self.client.get(url)
        self.assertEqual(len(ten_cars), len(five_cars))

    def test_list_and_booking_check_agree(self):
        from rentals import booking
        from .helpers import FRI_4, SAT_5, SUN_6, MON_7
        booking.add_block(self.car, SAT_5, SAT_5)
        for pickup, return_date in ((FRI_4, SAT_5), (FRI_4, SUN_6), (SUN_6, MON_7)):
            car = booking.with_availability(Car.objects.filter(pk=self.car.pk), pickup, return_date).get()
            self.assertEqual(not (car.booked or car.blocked), booking.is_available(self.car, pickup, return_date))
