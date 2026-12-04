from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from bloodbank.models import BloodInventory
from .models import BloodRequest


@transaction.atomic
def transition_request(request_id, target):
    expected = {"Approved": "Pending", "Rejected": "Pending", "Completed": "Approved"}
    if target not in expected:
        raise ValidationError("Invalid request status.")
    # Claim the transition before changing inventory; rollback on failure.
    changed = BloodRequest.objects.filter(pk=request_id, status=expected[target]).update(status=target)
    if not changed:
        raise ValidationError("Request is no longer in the required status.")
    item = BloodRequest.objects.get(pk=request_id)
    if target == "Approved":
        if item.units_required <= 0:
            raise ValidationError("Required units must be positive.")
        changed = BloodInventory.objects.filter(
            blood_group=item.blood_group, units_available__gte=item.units_required
        ).update(units_available=F("units_available") - item.units_required,
                 last_updated=timezone.now())
        if not changed:
            raise ValidationError(f"Insufficient available stock for {item.blood_group}.")
    # Approved requests already reserve stock. Completion never deducts twice.
    return item
