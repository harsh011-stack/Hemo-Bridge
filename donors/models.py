from django.db import models
from django.conf import settings


class Donor(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='donor_profile')

    BLOOD_GROUP_CHOICES = [
        ("A+", "A+"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B-", "B-"),
        ("AB+", "AB+"),
        ("AB-", "AB-"),
        ("O+", "O+"),
        ("O-", "O-"),
    ]

    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]

    name = models.CharField(max_length=100)

    email = models.EmailField(unique=True)

    phone = models.CharField(max_length=15)

    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BLOOD_GROUP_CHOICES
    )

    address = models.TextField()

    city = models.CharField(max_length=100)

    last_donation_date = models.DateField(
        null=True,
        blank=True
    )

    is_available = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.name} ({self.blood_group})"

# --------------------------------------------------
# DONOR DONATION HISTORY
# --------------------------------------------------

class DonationHistory(models.Model):

    donor = models.ForeignKey(
        Donor,
        on_delete=models.CASCADE,
        related_name="donation_history"
    )

    donation_date = models.DateField()

    units_donated = models.PositiveIntegerField(default=1)

    donation_location = models.CharField(
        max_length=200,
        blank=True
    )

    notes = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.donor.name} - {self.donation_date}"

    class Meta:
        ordering = ["-donation_date"]
