"""The whole marketplace, end to end, through real pages and the admin:
an office joins, lists a car, a tourist books and cancels, the owner acts."""
import re
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from rentals.models import Car, EmailLog, Office, Reservation

from .helpers import PinnedTodayMixin
from .test_office_apply import VALID
from .test_office_cars import NEW_CAR
from .test_photos import image_file

MEDIA = tempfile.mkdtemp(prefix="test-media-")
PASSWORD = "calm-blue-ferry-42"
DATES = "?pickup_date=2026-12-11&return_date=2026-12-13"


@override_settings(OWNER_EMAIL="saeed@example.com", SITE_URL="https://cars.example.com", MEDIA_ROOT=MEDIA)
class MarketplaceJourneyTests(PinnedTodayMixin, TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def post(self, client, url, data=None, **kwargs):
        with self.captureOnCommitCallbacks(execute=True):
            return client.post(url, data or {}, **kwargs)

    def test_three_sides_end_to_end(self):
        owner = Client()
        owner.force_login(User.objects.create_superuser("owner", "saeed@example.com", "test-only-password"))
        mehmet, anna = Client(), Client()

        # Mehmet's office applies; Saeed approves; Mehmet sets a password and logs in.
        self.post(mehmet, reverse("office:apply"), VALID)
        office = Office.objects.get()
        self.post(owner, reverse("admin:rentals_office_changelist"),
                  {"action": "approve_offices", "_selected_action": [office.pk]})
        link = re.search(r"https://cars\.example\.com(/office/set-password/\S+/)", mail.outbox[-1].body).group(1)
        form_url = mehmet.get(link, follow=True).redirect_chain[-1][0]
        mehmet.post(form_url, {"new_password1": PASSWORD, "new_password2": PASSWORD})
        mehmet.post(reverse("office:login"), {"username": "mehmet@example.com", "password": PASSWORD})

        # He lists a car with a photo.
        mehmet.post(reverse("office:car_add"), NEW_CAR)
        car = Car.objects.get()
        mehmet.post(reverse("office:photo_add", args=[car.pk]), {"photos": image_file(size=(400, 300))})

        # Anna finds it, sees the office, books it.
        listing = anna.get(reverse("car_list") + DATES)
        self.assertContains(listing, "Opel Corsa")
        self.assertContains(listing, "Permit TR-34-0001")
        done = self.post(anna, reverse("reserve", args=[car.pk]) + DATES,
                         {"name": "Anna", "email": "anna@example.com", "shown_total_try": "2600"}, follow=True)
        self.assertContains(done, "Istiklal Cd. 1, Beyoglu, Istanbul")
        booking = Reservation.objects.get()

        # Mehmet sees the booking on his home page.
        self.assertContains(mehmet.get(reverse("office:home")), "anna@example.com")

        # Anna cancels through her private link; the dates are free again.
        token = re.search(r"/booking/([\w-]+)/", next(m for m in mail.outbox if m.to == ["anna@example.com"]).body)
        self.assertEqual(token.group(1), booking.cancel_token)
        self.post(anna, reverse("booking_cancel", args=[booking.cancel_token]))
        self.assertNotContains(anna.get(reverse("car_list") + DATES), "Not available for these dates")

        # Saeed removes the listing with a reason and suspends the office.
        self.post(owner, reverse("admin:rentals_car_changelist"),
                  {"action": "remove_listings", "_selected_action": [car.pk], "apply": "1", "reason": "Test"})
        self.post(owner, reverse("admin:rentals_office_changelist"),
                  {"action": "suspend_offices", "_selected_action": [office.pk]})
        self.assertNotContains(anna.get(reverse("car_list") + DATES), "Opel Corsa")
        self.assertContains(mehmet.get(reverse("office:home")), "Your office is paused.")

        # Every email went out, none failed.
        self.assertFalse(EmailLog.objects.filter(status=EmailLog.Status.FAILED).exists())
        self.assertEqual(
            sorted(log.kind for log in EmailLog.objects.all()),
            sorted(["office_applied", "office_approved", "booking_confirmed", "booking_received",
                    "booking_cancelled_tourist", "booking_cancelled_office", "car_removed", "office_suspended"]),
        )
