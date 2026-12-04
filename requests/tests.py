import csv
import io

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from bloodbank.models import BloodInventory
from hospitals.models import Hospital
from .models import BloodRequest
from .services import transition_request


class RequestInventoryTests(TestCase):
    def setUp(self):
        hospital = Hospital.objects.create(
            name="Test Hospital", registration_number="TEST-1",
            email="hospital@example.com", phone="0000000000",
            address="Test address", city="Test city", is_verified=True)
        self.item = BloodRequest.objects.create(
            hospital=hospital, patient_name="Sample patient",
            blood_group="A+", units_required=3, reason="Test")
        self.stock = BloodInventory.objects.create(blood_group="A+", units_available=10)

    def assert_state(self, status, units):
        self.item.refresh_from_db()
        self.stock.refresh_from_db()
        self.assertEqual(self.item.status, status)
        self.assertEqual(self.stock.units_available, units)

    def test_approval_reserves_stock(self):
        transition_request(self.item.pk, "Approved")
        self.assert_state("Approved", 7)

    def test_insufficient_stock_rolls_back(self):
        self.stock.units_available = 2
        self.stock.save()
        with self.assertRaises(ValidationError):
            transition_request(self.item.pk, "Approved")
        self.assert_state("Pending", 2)

    def test_duplicate_approval(self):
        transition_request(self.item.pk, "Approved")
        with self.assertRaises(ValidationError):
            transition_request(self.item.pk, "Approved")
        self.assert_state("Approved", 7)

    def test_completion_does_not_deduct_again(self):
        transition_request(self.item.pk, "Approved")
        transition_request(self.item.pk, "Completed")
        with self.assertRaises(ValidationError):
            transition_request(self.item.pk, "Completed")
        self.assert_state("Completed", 7)

    def test_rejection_preserves_stock(self):
        transition_request(self.item.pk, "Rejected")
        self.assert_state("Rejected", 10)

    def test_pending_cannot_complete(self):
        with self.assertRaises(ValidationError):
            transition_request(self.item.pk, "Completed")
        self.assert_state("Pending", 10)

    def test_zero_units_rejected(self):
        self.item.units_required = 0
        self.item.save()
        with self.assertRaises(ValidationError):
            transition_request(self.item.pk, "Approved")
        self.assert_state("Pending", 10)


class ReportAccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(username="reportstaff", is_staff=True)
        self.regular = User.objects.create_user(username="regular")
        BloodInventory.objects.create(blood_group="A+", units_available=12)

    def test_anonymous_cannot_download(self):
        response = self.client.get(reverse("download_report", args=["inventory"]))
        self.assertEqual(response.status_code, 302)

    def test_nonstaff_cannot_download(self):
        self.client.force_login(self.regular)
        response = self.client.get(reverse("download_report", args=["inventory"]))
        self.assertEqual(response.status_code, 302)

    def test_staff_can_download_all_reports(self):
        self.client.force_login(self.staff)
        for kind, rows in [("inventory", 9), ("donors", 9), ("requests", 33)]:
            with self.subTest(kind=kind):
                response = self.client.get(reverse("download_report", args=[kind]))
                self.assertEqual(response.status_code, 200)
                self.assertIn("attachment", response["Content-Disposition"])
                data = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
                self.assertEqual(len(data), rows)
                if kind == "inventory":
                    self.assertIn(["A+", "12", "Available"], data)
                    self.assertIn(["A-", "", "Missing record"], data)

    def test_unknown_report_returns_404(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("download_report", args=["unknown"])).status_code, 404)
