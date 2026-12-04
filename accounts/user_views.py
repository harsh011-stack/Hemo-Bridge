from django.contrib.auth import get_user_model, logout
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


class PersonalDonorForm(DonorForm):
    class Meta(DonorForm.Meta):
        fields = ("name", "email", "phone", "date_of_birth", "gender",
                  "blood_group", "address", "city", "is_available")



def is_regular(user):
    return user.is_authenticated and user.is_active and not user.is_staff and not user.is_superuser and not Hospital.objects.filter(user=user).exists()


class RegularRegistrationForm(UserCreationForm):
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
def user_dashboard(request):
    if not is_regular(request.user):
        return redirect("login_selection")
    donor = Donor.objects.filter(user=request.user).first()
    form = PersonalDonorForm(request.POST if request.method == "POST" else None,
        instance=donor, initial={"name": request.user.get_full_name(), "email": request.user.email} if donor is None else None)
    if donor:
        for field in ("blood_group", "date_of_birth", "gender", "name", "email"):
            form.fields[field].disabled = True
    if request.method == "POST" and form.is_valid():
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
            return redirect("user_dashboard")
    history = donor.donation_history.all() if donor else []
    return render(request, "accounts/user_portal.html", {"mode": "dashboard",
        "donor": donor, "donor_form": form, "history": history})


@require_POST
def user_logout(request):
    logout(request)
    return redirect("login_selection")
