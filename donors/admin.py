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


    def has_delete_permission(self, request, obj=None):
        # Disable bulk deletion and preserve donors with donation records.
        if obj is None or obj.donation_history.exists():
            return False
        return super().has_delete_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.donation_history.exists():
            return ("blood_group",)
        return ()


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

    # All new records must go through the inventory-aware dashboard.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
