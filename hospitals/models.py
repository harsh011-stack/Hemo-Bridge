from django.db import models
from django.conf import settings


class Hospital(models.Model):

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='hospital_profile')

    name = models.CharField(max_length=150)

    registration_number = models.CharField(
        max_length=50,
        unique=True
    )

    email = models.EmailField(unique=True)

    phone = models.CharField(max_length=15)

    address = models.TextField()

    city = models.CharField(max_length=100)

    is_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name