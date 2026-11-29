"""Epic 2 story 5: an office blocks and unblocks dates (R8, AD-1, AD-2)."""
from datetime import date

from django.test import TestCase
from django.urls import reverse

from rentals import booking, offices
from rentals.booking import BookingUnavailable, create_reservation
from rentals.models import Block, Car
from rentals.samples import create_sample_office

from .helpers import FRI_4, MON_7, SAT_5, SUN_6, TUE_8, PinnedTodayMixin, error_under
from .test_office_login import office_with_user

ONE_CAR = [("Opel Corsa", "Manual", 5, 1300, 4000, "F", "U", "I")]


def car_list(client, pickup, return_date):
    return client.get(f"{reverse('car_list')}?pickup_date={pickup}&return_date={return_date}")


class BlockRuleTests(PinnedTodayMixin, TestCase):
    """Today is 1 Dec 2026."""

    def setUp(self):
        super().setUp()
        self.car = create_sample_office(cars=ONE_CAR).cars.get()

    def test_blocked_car_shows_unavailable_and_cannot_be_booked(self):
        booking.add_block(self.car, SAT_5, SUN_6)  # Sat and Sun closed
        response = car_list(self.client, FRI_4, MON_7)
        self.assertContains(response, "Not available for these dates")
        with self.assertRaises(BookingUnavailable):
            create_reservation(self.car, FRI_4, MON_7, "Anna", "anna@example.com")

    def test_edges_return_on_first_day_and_pick_up_after_last_day(self):
        booking.add_block(self.car, SAT_5, SUN_6)
        self.assertTrue(booking.is_available(self.car, FRI_4, SAT_5))   # returned the morning it starts
        self.assertTrue(booking.is_available(self.car, MON_7, TUE_8))   # picked up the day after
        self.assertFalse(booking.is_available(self.car, SUN_6, MON_7))  # picked up on its last day
        self.assertFalse(booking.is_available(self.car, FRI_4, SUN_6))

    def test_removing_the_block_frees_the_car(self):
        block = booking.add_block(self.car, SAT_5, SUN_6)
        booking.remove_block(block)
        self.assertTrue(booking.is_available(self.car, FRI_4, MON_7))

    def test_block_over_a_booking_is_refused(self):
        create_reservation(self.car, FRI_4, SUN_6, "Anna", "anna@example.com")
        with self.assertRaisesMessage(BookingUnavailable, "These dates have a booking."):
            booking.add_block(self.car, SAT_5, SAT_5)
        # The day the booking is returned can be blocked.
        booking.add_block(self.car, SUN_6, SUN_6)
        # A one-day block on the pickup day is refused.
        with self.assertRaises(BookingUnavailable):
            booking.add_block(self.car, FRI_4, FRI_4)


class BlockPageTests(PinnedTodayMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.office = office_with_user()
        self.car = Car.objects.create(office=self.office, name="Opel Corsa", transmission="Manual", seats=5,
                                      daily_rate_try=1300, deposit_try=4000, fuel_policy="F",
                                      mileage_limit="U", included="I")
        self.client.force_login(self.office.user)
        self.url = reverse("office:car_blocks", args=[self.car.pk])

    def test_office_blocks_dates_and_sees_them(self):
        response = self.client.post(self.url, {"first_day": "2026-12-11", "last_day": "2026-12-13"}, follow=True)
        self.assertContains(response, "Dates blocked.")
        self.assertContains(response, "Fri 11 Dec 2026")
        self.assertEqual(Block.objects.get().last_day, date(2026, 12, 13))

    def test_block_over_a_booking_shows_the_message(self):
        create_reservation(self.car, FRI_4, SUN_6, "Anna", "anna@example.com")
        response = self.client.post(self.url, {"first_day": "2026-12-05", "last_day": "2026-12-05"})
        self.assertContains(response, "These dates have a booking.")
        self.assertFalse(Block.objects.exists())

    def test_wrong_dates_are_refused(self):
        response = self.client.post(self.url, {"first_day": "2026-11-30", "last_day": "2026-11-29"})
        self.assertContains(response, error_under("first_day", "Please pick a first day from today onwards"), html=True)
        response = self.client.post(self.url, {"first_day": "2026-12-10", "last_day": "2026-12-09"})
        self.assertContains(response, error_under("last_day", "Please pick a last day on or after the first day"),
                            html=True)

    def test_remove_has_a_confirm_step(self):
        block = booking.add_block(self.car, SAT_5, SUN_6)
        url = reverse("office:block_remove", args=[self.car.pk, block.pk])
        self.assertContains(self.client.get(url), "Remove this block?")
        self.assertTrue(Block.objects.exists())
        self.client.post(url)
        self.assertFalse(Block.objects.exists())

    def test_another_offices_car_and_block_are_404(self):
        other = create_sample_office(name="Galata Cars", email="g@example.com", cars=ONE_CAR).cars.get()
        block = booking.add_block(other, SAT_5, SUN_6)
        self.assertEqual(self.client.get(reverse("office:car_blocks", args=[other.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("office:block_remove", args=[self.car.pk, block.pk])).status_code,
                         404)
        self.assertTrue(Block.objects.filter(pk=block.pk).exists())

    def test_paused_office_sees_blocks_but_cannot_change_them(self):
        booking.add_block(self.car, SAT_5, SUN_6)
        offices.suspend(self.office)
        page = self.client.get(self.url)
        self.assertContains(page, "Sat 5 Dec 2026")
        self.assertNotContains(page, "Block dates</button>")
        self.assertEqual(self.client.post(self.url, {"first_day": "2026-12-11", "last_day": "2026-12-12"}).status_code,
                         403)
