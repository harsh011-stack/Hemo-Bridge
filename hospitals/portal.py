from django import forms
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction, IntegrityError
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache

from .models import Hospital
from requests.models import BloodRequest
from bloodbank.models import BloodInventory
from django.db.models import Count, F
from django.contrib import messages


class HospitalRequestForm(forms.ModelForm):
    class Meta:
        model = BloodRequest
        fields = ("patient_name", "blood_group", "units_required", "urgency", "reason")

    def clean_units_required(self):
        units = self.cleaned_data["units_required"]
        if units < 1:
            raise ValidationError("Enter at least one unit.")
        return units


class HospitalAccountForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username",)


class HospitalProfileForm(forms.ModelForm):
    class Meta:
        model = Hospital
        fields = ("name", "registration_number", "email", "phone", "address", "city")


def register(request):
    account = HospitalAccountForm(request.POST or None)
    profile = HospitalProfileForm(request.POST or None)
    if request.method == "POST" and account.is_valid() and profile.is_valid():
        try:
            with transaction.atomic():
                user = account.save(commit=False)
                user.email = profile.cleaned_data['email']
                user.save()
                hospital = profile.save(commit=False)
                hospital.user = user
                hospital.is_verified = False
                hospital.save()
        except IntegrityError:
            profile.add_error(None, "An account or hospital with these details already exists.")
        else:
            return redirect("hospital_login")
    return render(request, "hospitals/portal.html", {"mode": "register", "account": account, "form": profile})


class HospitalAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_staff or not Hospital.objects.filter(user=user).exists():
            raise ValidationError("Use a registered hospital account.")


class HospitalLoginView(LoginView):
    template_name = "hospitals/portal.html"
    authentication_form = HospitalAuthenticationForm
    next_page = reverse_lazy("hospital_portal")
    extra_context = {"mode": "login"}


@never_cache
@login_required(login_url="hospital_login")
def portal(request, page="overview"):
    hospital = Hospital.objects.filter(user=request.user).first()
    if request.user.is_staff or hospital is None:
        return redirect("hospital_login")
    form = HospitalRequestForm(request.POST if request.method == "POST" else None,
                               initial={"blood_group": request.GET.get("blood_group", "")})
    if request.method == "POST":
        if page not in ("overview", "new"):
            from django.http import HttpResponseNotAllowed
            return HttpResponseNotAllowed(["GET"])
        if not hospital.is_verified:
            raise PermissionDenied
        if form.is_valid():
            with transaction.atomic():
                # Claim a verified profile before accepting a request.
                if not Hospital.objects.filter(pk=hospital.pk, user=request.user,
                    is_verified=True).update(is_verified=F("is_verified")):
                    raise PermissionDenied
                item = form.save(commit=False)
                item.hospital = hospital
                item.status = "Pending"
                item.save()
            messages.success(request, "Blood request submitted successfully.")
            return redirect("hospital_portal")
    requests = hospital.blood_requests.order_by("-request_date") if hospital.is_verified else []
    counts = dict(requests.order_by().values("status").annotate(count=Count("id")).values_list("status", "count")) if hospital.is_verified else {}
    stats = [{"label": "Total", "count": sum(counts.values())}] + [
        {"label": status, "count": counts.get(status, 0)} for status, _ in BloodRequest.STATUS_CHOICES]
    stock = dict(BloodInventory.objects.values_list("blood_group", "units_available")) if hospital.is_verified else {}
    inventory = [{"group": group, "units": stock.get(group)} for group, _ in BloodInventory.BLOOD_GROUP_CHOICES]
    return render(request, "hospitals/portal.html", {"mode": "portal", "hospital": hospital,
        "requests": requests, "form": form, "stats": stats, "inventory": inventory, "page": "new" if request.method == "POST" else page})


@require_POST
def hospital_logout(request):
    logout(request)
    return redirect("hospital_login")
