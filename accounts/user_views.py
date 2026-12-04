from django.contrib.auth import get_user_model, logout, update_session_auth_hash
from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from hospitals.models import Hospital
from donors.models import Donor
from donors.forms import DonorForm
from django.db import transaction, IntegrityError
from django.contrib import messages
from django.views.decorators.http import require_http_methods


class AccountDetailsForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ("first_name", "last_name", "email")


class PersonalDonorForm(DonorForm):
    class Meta(DonorForm.Meta):
        fields = ("name", "email", "phone", "date_of_birth", "gender",
                  "blood_group", "address", "city", "is_available")



def is_regular(user):
    return user.is_authenticated and user.is_active and not user.is_staff and not user.is_superuser and not Hospital.objects.filter(user=user).exists()


class RegularRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")


class RegularAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not is_regular(user):
            raise ValidationError("Please use the login page for your account type.")


def login_selection(request):
    return render(request, "accounts/user_portal.html", {"mode": "selection"})


def user_register(request):
    form = RegularRegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("user_login")
    return render(request, "accounts/user_portal.html", {"mode": "register", "form": form})


class UserLoginView(LoginView):
    template_name = "accounts/user_portal.html"
    authentication_form = RegularAuthenticationForm
    next_page = reverse_lazy("user_dashboard")
    extra_context = {"mode": "login"}


@never_cache
@login_required(login_url="user_login")
@require_http_methods(["GET", "POST"])
def user_dashboard(request, page="overview"):
    if not is_regular(request.user):
        return redirect("login_selection")
    donor = Donor.objects.filter(user=request.user).first()
    routes = {"overview": "user_dashboard", "profile": "user_profile", "donor": "user_donor", "eligibility": "user_eligibility", "password": "user_password", "history": "user_history"}
    # Keep legacy dashboard POSTs working for existing clients and tests.
    action = (request.POST.get("action", "donor") if page == "overview" else {"profile": "account", "donor": "donor", "password": "password"}.get(page, "")) if request.method == "POST" else ""
    destination = routes[page]
    if request.method == "POST" and page in ("history", "eligibility"):
        from django.http import HttpResponseNotAllowed
        return HttpResponseNotAllowed(["GET"])
    account_form = AccountDetailsForm(request.POST if action == "account" else None, instance=request.user)
    password_form = PasswordChangeForm(request.user, request.POST if action == "password" else None)
    if action == "account" and account_form.is_valid():
        account_form.save()
        messages.success(request, "Account details updated.")
        return redirect(destination)
    if action == "password" and password_form.is_valid():
        user = password_form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Password changed successfully.")
        return redirect(destination)
    form = PersonalDonorForm(request.POST if action == "donor" else None,
        instance=donor, initial={"name": request.user.get_full_name(), "email": request.user.email} if donor is None else None)
    if donor:
        for field in ("blood_group", "date_of_birth", "gender", "name", "email"):
            form.fields[field].disabled = True
    if action == "donor" and form.is_valid():
        try:
            with transaction.atomic():
                if donor:
                    Donor.objects.filter(pk=donor.pk, user=request.user).update(
                        phone=form.cleaned_data["phone"], address=form.cleaned_data["address"],
                        city=form.cleaned_data["city"], is_available=form.cleaned_data["is_available"])
                else:
                    item = form.save(commit=False)
                    item.user = request.user
                    item.save()
        except IntegrityError:
            form.add_error(None, "A donor record already exists. Contact an administrator for assistance.")
        else:
            messages.success(request, "Donor profile saved.")
            return redirect(destination)
    history = donor.donation_history.all() if donor else []
    next_date = donor.last_donation_date + timedelta(days=90) if donor and donor.last_donation_date else None
    interval_met = next_date <= timezone.localdate() if next_date else None
    return render(request, "accounts/user_portal.html", {"mode": "dashboard", "page": ({"account": "profile", "password": "password", "donor": "donor"}.get(action, page) if request.method == "POST" else page),
        "donor": donor, "donor_form": form, "history": history,
        "account_form": account_form, "password_form": password_form,
        "next_date": next_date, "interval_met": interval_met})


@require_POST
def user_logout(request):
    logout(request)
    return redirect("login_selection")
