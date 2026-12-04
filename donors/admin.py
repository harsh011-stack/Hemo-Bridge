from django.contrib import admin
from .models import Donor, DonationHistory


@admin.register(Donor)
class DonorAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "blood_group",
        "phone",
        "city",
        "is_available",
    )

    list_filter = (
        "blood_group",
        "gender",
        "is_available",
        "city",
    )

    search_fields = (
        "name",
        "email",
        "phone",
    )


@admin.register(DonationHistory)
class DonationHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "donor",
        "donation_date",
        "units_donated",
        "donation_location",
    )

    list_filter = (
        "donation_date",
        "donation_location",
    )

    search_fields = (
        "donor__name",
        "donor__email",
    )

    ordering = ("-donation_date",)