from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from bloodbank.models import BloodInventory
from .models import Donor, DonationHistory


class DonationTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(username="donorstaff", is_staff=True)
        self.client.force_login(self.staff)
        self.donor = Donor.objects.create(
            name="Sample Donor", email="donor@example.com", phone="1234567890",
            date_of_birth=date(1995, 1, 1), gender="Male", blood_group="A+",
            address="Test address", city="Test city")
        self.stock = BloodInventory.objects.create(blood_group="A+", units_available=5)
        self.today = timezone.localdate()

    def record(self, cleared=True, day=None, units=1):
        data = {"donor": self.donor.pk, "donation_date": (day or self.today).isoformat(),
                "units_donated": units, "donation_location": "Test center", "notes": ""}
        if cleared:
            data["cleared_for_inventory"] = "yes"
        return self.client.post(reverse("donation_history"), data)

    def assert_stock(self, units):
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.units_available, units)

    def test_cleared_donation_adds_stock(self):
        self.assertEqual(self.record().status_code, 302)
        self.assert_stock(6)
        self.donor.refresh_from_db()
        self.assertEqual(self.donor.last_donation_date, self.today)
        self.assertEqual(DonationHistory.objects.count(), 1)

    def test_uncleared_donation_preserves_stock(self):
        self.assertEqual(self.record(cleared=False).status_code, 302)
        self.assert_stock(5)
        self.assertEqual(DonationHistory.objects.count(), 1)

    def test_duplicate_donation_does_not_add_stock(self):
        self.record()
        self.assertEqual(self.record().status_code, 200)
        self.assert_stock(6)
        self.assertEqual(DonationHistory.objects.count(), 1)

    def test_future_donation_rejected(self):
        self.assertEqual(self.record(day=self.today + timedelta(days=1)).status_code, 200)
        self.assert_stock(5)
        self.assertFalse(DonationHistory.objects.exists())

    def test_zero_units_rejected(self):
        self.assertEqual(self.record(units=0).status_code, 200)
        self.assert_stock(5)
        self.assertFalse(DonationHistory.objects.exists())

    def test_older_donation_preserves_latest_date(self):
        self.record()
        self.record(day=self.today - timedelta(days=100))
        self.donor.refresh_from_db()
        self.assertEqual(self.donor.last_donation_date, self.today)
        self.assert_stock(7)

    def test_donor_with_history_cannot_be_deleted(self):
        self.record()
        response = self.client.post(reverse("delete_donor", args=[self.donor.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Donor.objects.filter(pk=self.donor.pk).exists())
        self.assertEqual(DonationHistory.objects.count(), 1)
        self.assert_stock(6)

    def test_anonymous_cannot_record_donation(self):
        self.client.logout()
        self.assertEqual(self.record().status_code, 302)
        self.assertFalse(DonationHistory.objects.exists())
        self.assert_stock(5)

    def test_nonstaff_cannot_record_donation(self):
        user = get_user_model().objects.create_user(username="regular")
        self.client.force_login(user)
        self.assertEqual(self.record().status_code, 302)
        self.assertFalse(DonationHistory.objects.exists())
        self.assert_stock(5)
