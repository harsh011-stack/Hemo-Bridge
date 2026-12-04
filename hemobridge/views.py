from django.shortcuts import render
from bloodbank.models import BloodInventory
from donors.models import Donor
from hospitals.models import Hospital


def home(request):
    stock = dict(BloodInventory.objects.values_list("blood_group", "units_available"))
    dashboard = "login_selection"
    if request.user.is_authenticated:
        if request.user.is_staff:
            dashboard = "dashboard"
        elif Hospital.objects.filter(user=request.user).exists():
            dashboard = "hospital_portal"
        else:
            dashboard = "user_dashboard"
    return render(request, "Home.html", {
        "inventory": [{"group": group, "units": stock.get(group)} for group, _ in BloodInventory.BLOOD_GROUP_CHOICES],
        "total_units": sum(stock.values()),
        "donor_count": Donor.objects.count(),
        "hospital_count": Hospital.objects.filter(is_verified=True).count(),
        "dashboard_link": dashboard,
    })
