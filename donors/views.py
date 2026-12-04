from django.shortcuts import render, redirect, get_object_or_404
from .models import Donor, DonationHistory
from .forms import DonationHistoryForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from .forms import DonationHistoryForm
from .models import DonationHistory
from django.contrib import messages
from datetime import timedelta
from django.contrib.auth.decorators import login_required

from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Q, F
from bloodbank.models import BloodInventory
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)
from django.utils import timezone

from .forms import DonorForm
from .models import Donor


# Demonstration interval only.
# Actual donor eligibility must be confirmed by qualified staff.
DONATION_WAITING_PERIOD_DAYS = 90


# --------------------------------------------------
# DONOR REGISTRATION
# --------------------------------------------------

def donor_register(request):

    if request.method == "POST":
        form = DonorForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("donor_success")

    else:
        form = DonorForm()

    return render(
        request,
        "donors/donor_register.html",
        {"form": form}
    )


# --------------------------------------------------
# DONOR REGISTRATION SUCCESS
# --------------------------------------------------

def donor_success(request):

    return render(
        request,
        "donors/donor_success.html"
    )


# --------------------------------------------------
# DONOR MANAGEMENT
# --------------------------------------------------

@staff_member_required(login_url="staff_login")
def donor_management(request):

    donors = Donor.objects.all().order_by("-created_at")

    # Get filter values
    search_query = request.GET.get("search", "").strip()
    selected_blood_group = request.GET.get("blood_group", "")
    selected_city = request.GET.get("city", "")
    selected_availability = request.GET.get("availability", "")

    # Search donors
    if search_query:
        donors = donors.filter(
            Q(name__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(phone__icontains=search_query)
            | Q(city__icontains=search_query)
        )

    # Blood group filter
    if selected_blood_group:
        donors = donors.filter(
            blood_group=selected_blood_group
        )

    # City filter
    if selected_city:
        donors = donors.filter(
            city__iexact=selected_city
        )

    # Availability filter
    if selected_availability == "available":
        donors = donors.filter(is_available=True)

    elif selected_availability == "unavailable":
        donors = donors.filter(is_available=False)

    # Calculate estimated donation dates
    today = timezone.localdate()

    for donor in donors:

        donor.estimated_next_donation_date = None
        donor.eligibility_information = ""
        donor.eligibility_status = ""

        if not donor.last_donation_date:

            donor.eligibility_information = (
                "Last donation date not recorded"
            )
            donor.eligibility_status = "Date Not Recorded"

        elif donor.last_donation_date > today:

            donor.eligibility_information = (
                "Check recorded donation date"
            )
            donor.eligibility_status = "Check Date"

        else:

            donor.estimated_next_donation_date = (
                donor.last_donation_date
                + timedelta(days=DONATION_WAITING_PERIOD_DAYS)
            )

            if today >= donor.estimated_next_donation_date:

                donor.eligibility_information = (
                    "Estimated interval reached - screening required"
                )
                donor.eligibility_status = "Screening Required"

            else:

                donor.eligibility_information = (
                    "Waiting period not reached"
                )
                donor.eligibility_status = "Waiting Period"

    # Count filtered donors
    matching_donors = donors.count()

    # Get unique cities
    cities = (
        Donor.objects
        .exclude(city__isnull=True)
        .exclude(city__exact="")
        .values_list("city", flat=True)
        .distinct()
        .order_by("city")
    )

    # Overall donor statistics
    total_donors = Donor.objects.count()

    available_donors = Donor.objects.filter(
        is_available=True
    ).count()

    unavailable_donors = Donor.objects.filter(
        is_available=False
    ).count()

    blood_groups_count = (
        Donor.objects
        .values("blood_group")
        .distinct()
        .count()
    )

    # Template context
    context = {
        "donors": donors,
        "matching_donors": matching_donors,
        "cities": cities,

        "search_query": search_query,
        "selected_blood_group": selected_blood_group,
        "selected_city": selected_city,
        "selected_availability": selected_availability,

        "blood_group_choices": Donor.BLOOD_GROUP_CHOICES,

        "total_donors": total_donors,
        "available_donors": available_donors,
        "unavailable_donors": unavailable_donors,
        "blood_groups_count": blood_groups_count,
    }

    return render(
        request,
        "dashboard/donors.html",
        context
    )


# --------------------------------------------------
# EDIT DONOR DETAILS
# --------------------------------------------------

@staff_member_required(login_url="staff_login")
def edit_donor(request, donor_id):

    donor = get_object_or_404(
        Donor,
        id=donor_id
    )

    if request.method == "POST":

        form = DonorForm(
            request.POST,
            instance=donor
        )

        if donor.donation_history.exists():
            form.fields["blood_group"].disabled = True

        if form.is_valid():
            form.save()
            return redirect("donor_management")

    else:

        form = DonorForm(instance=donor)
        if donor.donation_history.exists():
            form.fields["blood_group"].disabled = True

    context = {
        "form": form,
        "donor": donor,
    }

    return render(
        request,
        "donors/edit_donor.html",
        context
    )


# --------------------------------------------------
# DELETE DONOR
# --------------------------------------------------

@staff_member_required(login_url="staff_login")
def delete_donor(request, donor_id):

    donor = get_object_or_404(
        Donor,
        id=donor_id
    )

    # Delete only after confirmation through POST
    if request.method == "POST":

        with transaction.atomic():
            Donor.objects.filter(pk=donor.pk).update(is_available=F("is_available"))
            if donor.donation_history.exists():
                return render(request, "donors/delete_donor.html", {
                    "donor": donor,
                    "protected": True,
                })
            donor.delete()

        return redirect("donor_management")

    # GET request displays confirmation page
    return render(
        request,
        "donors/delete_donor.html",
        {"donor": donor, "protected": donor.donation_history.exists()}
    )
    # DONATION HISTORY MANAGEMENT


@staff_member_required(login_url="staff_login")
def donation_history(request):

    donations = DonationHistory.objects.select_related("donor").all()

    if request.method == "POST":
        form = DonationHistoryForm(request.POST)

        
        if form.is_valid():
            with transaction.atomic():
                donor = form.cleaned_data["donor"]
                # Serialize submissions for this donor (including SQLite writes).
                Donor.objects.filter(pk=donor.pk).update(is_available=F("is_available"))
                if DonationHistory.objects.filter(
                    donor=donor, donation_date=form.cleaned_data["donation_date"]
                ).exists():
                    form.add_error("donation_date", "A donation is already recorded for this donor on this date.")
                else:
                    donation = form.save()
                    donor = donation.donor
                    Donor.objects.filter(pk=donor.pk).filter(
                        Q(last_donation_date__isnull=True)
                        | Q(last_donation_date__lt=donation.donation_date)
                    ).update(last_donation_date=donation.donation_date)

                    # Only explicitly cleared units enter available inventory.
                    if request.POST.get("cleared_for_inventory") == "yes":
                        inventory, _ = BloodInventory.objects.get_or_create(
                            blood_group=donor.blood_group
                        )
                        BloodInventory.objects.filter(pk=inventory.pk).update(
                            units_available=F("units_available") + donation.units_donated,
                            last_updated=timezone.now(),
                        )
                        messages.success(request, "Donation recorded and cleared units added to stock.")
                    else:
                        messages.success(request, "Donation recorded. Available stock unchanged.")

            if not form.errors:
                return redirect("donation_history")


    else:
        form = DonationHistoryForm()

    # DONATION STATISTICS

    total_donors = Donor.objects.count()

    total_donations = DonationHistory.objects.count()

    total_units = sum(
        DonationHistory.objects.values_list(
            "units_donated",
            flat=True
        )
    )

    current_month = timezone.localdate().month
    current_year = timezone.localdate().year

    recent_donations = DonationHistory.objects.filter(
        donation_date__month=current_month,
        donation_date__year=current_year
    ).count()

    context = {
        "form": form,
        "donations": donations,
        "total_donors": total_donors,
        "total_donations": total_donations,
        "total_units": total_units,
        "recent_donations": recent_donations,
    }

    return render(
        request,
        "donors/donation_history.html",
        context
    )

# --------------------------------------------------
# INDIVIDUAL DONOR DONATION HISTORY
# --------------------------------------------------

@staff_member_required(login_url="staff_login")
def donor_donation_history(request, donor_id):

    donor = get_object_or_404(Donor, id=donor_id)

    donations = donor.donation_history.all().order_by(
        "-donation_date"
    )

    total_donations = donations.count()

    total_units = sum(
        donations.values_list("units_donated", flat=True)
    )

    context = {
        "donor": donor,
        "donations": donations,
        "total_donations": total_donations,
        "total_units": total_units,
    }

    return render(
        request,
        "donors/donor_donation_history.html",
        context
    )

