from django.core.exceptions import ValidationError
from .services import transition_request
from django.contrib import admin, messages
from django.db import transaction

from .models import BloodRequest
from bloodbank.models import BloodInventory


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):

    list_display = (
        "patient_name",
        "hospital",
        "blood_group",
        "units_required",
        "urgency",
        "status",
        "request_date",
    )

    list_filter = (
        "blood_group",
        "urgency",
        "status",
        "request_date",
    )

    search_fields = (
        "patient_name",
        "hospital__name",
        "blood_group",
    )

    ordering = (
        "-request_date",
    )

    actions = ["approve_requests", "reject_requests", "complete_requests"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return ("hospital", "patient_name", "blood_group", "units_required",
                "urgency", "reason", "status", "request_date")

    def _apply(self, request, queryset, target):
        for pk in queryset.values_list("pk", flat=True):
            try:
                transition_request(pk, target)
                self.message_user(request, f"Request {pk}: {target}.", messages.SUCCESS)
            except ValidationError as exc:
                self.message_user(request, "; ".join(exc.messages), messages.ERROR)

    @admin.action(description="Approve selected blood requests")
    def approve_requests(self, request, queryset):
        self._apply(request, queryset, "Approved")

    @admin.action(description="Reject selected blood requests")
    def reject_requests(self, request, queryset):
        self._apply(request, queryset, "Rejected")

    @admin.action(description="Complete selected blood requests")
    def complete_requests(self, request, queryset):
        self._apply(request, queryset, "Completed")
