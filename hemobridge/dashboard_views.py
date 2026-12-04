from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction, models
from django.db.models import Sum, Count
from django.shortcuts import get_object_or_404, redirect, render

from donors.models import Donor
from bloodbank.models import BloodInventory
from hospitals.models import Hospital
from requests.models import BloodRequest


# ============================================================
# ADMIN DASHBOARD
# ============================================================

@staff_member_required(login_url="staff_login")
def dashboard(request):

    total_donors = Donor.objects.count()

    total_hospitals = Hospital.objects.count()

    total_requests = BloodRequest.objects.count()

    pending_requests = BloodRequest.objects.filter(
        status="Pending"
    ).count()

    emergency_requests = BloodRequest.objects.filter(
        urgency="Emergency",
        status="Pending"
    ).count()

    total_blood_units = (
        BloodInventory.objects.aggregate(
            total=Sum("units_available")
        )["total"] or 0
    )

    # Include all eight groups, distinguishing missing records from zero stock.
    stock = dict(BloodInventory.objects.values_list("blood_group", "units_available"))
    maximum = max([1, *stock.values()])
    blood_inventory = []
    for group, _ in BloodInventory.BLOOD_GROUP_CHOICES:
        units = stock.get(group, 0)
        status = ("Missing record" if group not in stock else
                  "Out of stock" if units == 0 else
                  "Critical" if units < 5 else
                  "Low stock" if units < 10 else "Available")
        blood_inventory.append({
            "blood_group": group, "units_available": units,
            "stock_status": status, "missing": group not in stock,
            "percent": round(units * 100 / maximum),
        })
    low_stock_blood = [row for row in blood_inventory if row["units_available"] < 10]
    counts = dict(BloodRequest.objects.values("status").annotate(
        count=Count("id")).values_list("status", "count"))
    request_stats = [
        {"status": status, "count": counts.get(status, 0),
         "percent": round(counts.get(status, 0) * 100 / max(1, total_requests))}
        for status, _ in BloodRequest.STATUS_CHOICES
    ]

    emergency_pending = (
        BloodRequest.objects
        .filter(
            urgency="Emergency",
            status="Pending"
        )
        .select_related("hospital")
        .order_by("-request_date")
    )

    recent_requests = (
        BloodRequest.objects
        .select_related("hospital")
        .order_by("-request_date")[:10]
    )

    context = {
        "total_donors": total_donors,
        "total_hospitals": total_hospitals,
        "total_requests": total_requests,
        "pending_requests": pending_requests,
        "emergency_requests": emergency_requests,
        "total_blood_units": total_blood_units,
        "blood_inventory": blood_inventory,
        "request_stats": request_stats,
        "low_stock_blood": low_stock_blood,
        "emergency_pending": emergency_pending,
        "recent_requests": recent_requests,
    }

    return render(
        request,
        "dashboard/dashboard.html",
        context
    )


# ============================================================
# REQUEST MANAGEMENT
# ============================================================

@staff_member_required(login_url="staff_login")
def dashboard_requests(request):

    # --------------------------------------------------------
    # BASE QUERY
    #
    # Pending requests are shown first.
    #
    # Priority:
    # 1. Emergency
    # 2. Urgent
    # 3. Normal
    #
    # After pending requests, approved/rejected/completed
    # requests are shown.
    # --------------------------------------------------------

    blood_requests = (
        BloodRequest.objects
        .select_related("hospital")
        .order_by(
            models.Case(
                models.When(
                    status="Pending",
                    then=0
                ),
                default=1,
                output_field=models.IntegerField(),
            ),

            models.Case(
                models.When(
                    status="Pending",
                    urgency="Emergency",
                    then=0
                ),
                models.When(
                    status="Pending",
                    urgency="Urgent",
                    then=1
                ),
                models.When(
                    status="Pending",
                    urgency="Normal",
                    then=2
                ),
                default=3,
                output_field=models.IntegerField(),
            ),

            "-request_date",
        )
    )

    # --------------------------------------------------------
    # GET FILTER VALUES
    # --------------------------------------------------------

    search_query = request.GET.get(
        "search",
        ""
    ).strip()

    selected_status = request.GET.get(
        "status",
        ""
    )

    selected_urgency = request.GET.get(
        "urgency",
        ""
    )

    selected_blood_group = request.GET.get(
        "blood_group",
        ""
    )

    # --------------------------------------------------------
    # SEARCH BY PATIENT OR HOSPITAL
    # --------------------------------------------------------

    if search_query:

        blood_requests = blood_requests.filter(
            models.Q(
                patient_name__icontains=search_query
            )
            |
            models.Q(
                hospital__name__icontains=search_query
            )
        )

    # --------------------------------------------------------
    # STATUS FILTER
    # --------------------------------------------------------

    if selected_status:

        blood_requests = blood_requests.filter(
            status=selected_status
        )

    # --------------------------------------------------------
    # URGENCY FILTER
    # --------------------------------------------------------

    if selected_urgency:

        blood_requests = blood_requests.filter(
            urgency=selected_urgency
        )

    # --------------------------------------------------------
    # BLOOD GROUP FILTER
    # --------------------------------------------------------

    if selected_blood_group:

        blood_requests = blood_requests.filter(
            blood_group=selected_blood_group
        )

    # --------------------------------------------------------
    # CONTEXT
    # --------------------------------------------------------

    context = {
        "blood_requests": blood_requests,

        "search_query": search_query,

        "selected_status": selected_status,

        "selected_urgency": selected_urgency,

        "selected_blood_group": selected_blood_group,
    }

    return render(
        request,
        "dashboard/requests.html",
        context
    )


from requests.services import transition_request
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST


def _transition(request, request_id, target):
    get_object_or_404(BloodRequest, pk=request_id)
    try:
        transition_request(request_id, target)
        messages.success(request, f"Blood request {target.lower()} successfully.")
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    return redirect("dashboard_requests")


@staff_member_required(login_url="staff_login")
@require_POST
def approve_dashboard_request(request, request_id):
    return _transition(request, request_id, "Approved")


@staff_member_required(login_url="staff_login")
@require_POST
def reject_dashboard_request(request, request_id):
    return _transition(request, request_id, "Rejected")


@staff_member_required(login_url="staff_login")
@require_POST
def complete_dashboard_request(request, request_id):
    return _transition(request, request_id, "Completed")
