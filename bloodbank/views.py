from django.shortcuts import render
from hospitals.models import Hospital
from .models import BloodInventory


def blood_availability(request):
    group = request.GET.get("blood_group", "")
    groups = [value for value, label in BloodInventory.BLOOD_GROUP_CHOICES]
    searched = "blood_group" in request.GET
    valid = group in groups
    result = BloodInventory.objects.filter(blood_group=group).first() if valid else None
    back = "home"
    hospital = None
    if request.user.is_authenticated:
        if request.user.is_staff:
            back = "dashboard"
        else:
            hospital = Hospital.objects.filter(user=request.user).first()
            back = "hospital_portal" if hospital else "user_dashboard"
    return render(request, "bloodbank/blood_availability.html", {
        "groups": groups, "selected_blood_group": group, "searched": searched,
        "valid": valid, "result": result, "back": back,
        "can_request": bool(hospital and hospital.is_verified),
    })
