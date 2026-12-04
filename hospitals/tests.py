from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Hospital
from requests.models import BloodRequest


class HospitalPortalTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("hospital")
        self.other = get_user_model().objects.create_user("other_hospital")
        self.hospital = Hospital.objects.create(user=self.user, name="Demo Hospital",
            registration_number="TEST-1", email="one@example.test", phone="1234567890",
            address="Demo", city="Demo", is_verified=True)
        self.second = Hospital.objects.create(user=self.other, name="Other Hospital",
            registration_number="TEST-2", email="two@example.test", phone="1234567890",
            address="Demo", city="Demo", is_verified=True)
        self.payload = {"patient_name": "Demo patient", "blood_group": "A+",
            "units_required": 2, "urgency": "Normal", "reason": "Test",
            "hospital": self.second.pk, "status": "Approved"}

    def test_anonymous_cannot_submit(self):
        self.assertEqual(self.client.post(reverse("hospital_portal"), self.payload).status_code, 302)
        self.assertFalse(BloodRequest.objects.exists())

    def test_unverified_cannot_submit(self):
        self.hospital.is_verified = False
        self.hospital.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(reverse("hospital_portal"), self.payload).status_code, 403)
        self.assertFalse(BloodRequest.objects.exists())

    def test_submission_uses_authenticated_hospital(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.post(reverse("hospital_portal"), self.payload),
                             reverse("hospital_portal"))
        item = BloodRequest.objects.get()
        self.assertEqual(item.hospital, self.hospital)
        self.assertEqual(item.status, "Pending")

    def test_private_request_history(self):
        BloodRequest.objects.create(hospital=self.second, patient_name="Other patient",
            blood_group="AB-", units_required=93, urgency="Emergency", reason="Test")
        self.client.force_login(self.user)
        response = self.client.get(reverse("hospital_portal"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["requests"]), [])

    def test_public_post_disabled(self):
        self.assertEqual(self.client.post(reverse("blood_request"), self.payload).status_code, 405)
        self.assertFalse(BloodRequest.objects.exists())
