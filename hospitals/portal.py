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
                user = account.save()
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
def portal(request):
    hospital = Hospital.objects.filter(user=request.user).first()
    if request.user.is_staff or hospital is None:
        return redirect("hospital_login")
    requests = hospital.blood_requests.order_by("-request_date") if hospital.is_verified else []
    return render(request, "hospitals/portal.html", {"mode": "portal", "hospital": hospital, "requests": requests})


@require_POST
def hospital_logout(request):
    logout(request)
    return redirect("hospital_login")
