from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from donors.models import Donor, DonationHistory
from bloodbank.models import BloodInventory
from datetime import date


class UserPortalTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("regular", password="Demo-pass-5831!")
        self.other = get_user_model().objects.create_user("other", password="Demo-pass-5831!")
        self.staff = get_user_model().objects.create_user("staff", is_staff=True)

    def test_anonymous_dashboard(self):
        self.assertRedirects(self.client.get(reverse("user_dashboard")),
                             reverse("user_login") + "?next=" + reverse("user_dashboard"))

    def test_staff_cannot_use_user_dashboard(self):
        self.client.force_login(self.staff)
        self.assertRedirects(self.client.get(reverse("user_dashboard")), reverse("login_selection"))

    def test_registration(self):
        response = self.client.post(reverse("user_register"), {
            "username": "new_regular", "first_name": "Demo", "last_name": "User",
            "email": "demo@example.test", "password1": "Demo-pass-5831!", "password2": "Demo-pass-5831!"})
        self.assertRedirects(response, reverse("user_login"))
        self.assertFalse(get_user_model().objects.get(username="new_regular").is_staff)

    def test_account_edit(self):
        self.client.force_login(self.user)
        self.client.post(reverse("user_dashboard"), {"action": "account", "first_name": "Updated",
            "last_name": "User", "email": "updated@example.test", "is_staff": "true"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Updated")
        self.assertFalse(self.user.is_staff)

    def test_password_change(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("user_dashboard"), {"action": "password",
            "old_password": "Demo-pass-5831!", "new_password1": "Different-pass-6284!",
            "new_password2": "Different-pass-6284!"})
        self.assertRedirects(response, reverse("user_dashboard"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Different-pass-6284!"))

    def test_private_history(self):
        donor = Donor.objects.create(user=self.other, name="Other donor", email="other@example.test",
            phone="1234567890", date_of_birth=date(1990, 1, 1), gender="Other",
            blood_group="A+", address="Demo", city="Demo")
        DonationHistory.objects.create(donor=donor, donation_date=date(2020, 1, 1),
            units_donated=1, donation_location="Private location marker")
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(reverse("user_dashboard")), "Private location marker")

    def test_home_inventory(self):
        BloodInventory.objects.create(blood_group="A+", units_available=17)
        self.assertContains(self.client.get(reverse("home")), "17 units")


class RecoveryTests(TestCase):
    def setUp(self):
        from hospitals.models import Hospital
        self.regular = get_user_model().objects.create_user("recovery_user", email="user@example.test", password="Demo-pass-5831!")
        self.hospital = get_user_model().objects.create_user("recovery_hospital", email="hospital@example.test", password="Demo-pass-5831!")
        Hospital.objects.create(user=self.hospital, name="Demo Hospital", registration_number="REC-1", email=self.hospital.email, phone="1234567890", address="Demo", city="Demo")

    def test_username_recovery(self):
        from django.core import mail
        self.assertRedirects(self.client.post(reverse("user_forgot_username"), {"email": self.regular.email}), reverse("recovery_sent"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.regular.username, mail.outbox[0].body)

    def test_hospital_role_isolation(self):
        from django.core import mail
        self.assertRedirects(self.client.post(reverse("user_forgot_password"), {"email": self.hospital.email}), reverse("recovery_sent"))
        self.assertEqual(len(mail.outbox), 0)
        self.assertRedirects(self.client.post(reverse("hospital_forgot_password"), {"email": self.hospital.email}), reverse("recovery_sent"))
        self.assertEqual(len(mail.outbox), 1)

    def test_unknown_email_generic_response(self):
        from django.core import mail
        self.assertRedirects(self.client.post(reverse("user_forgot_username"), {"email": "missing@example.test"}), reverse("recovery_sent"))
        self.assertEqual(len(mail.outbox), 0)
