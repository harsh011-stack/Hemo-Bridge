from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.contrib.auth import get_user_model
from django import forms
from django.core.mail import send_mail
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.conf import settings
from hospitals.models import Hospital


def matching_users(email, role):
    users = get_user_model().objects.filter(email__iexact=email, is_active=True, is_staff=False, is_superuser=False)
    for user in users:
        hospital = Hospital.objects.filter(user=user).exists()
        if user.has_usable_password() and hospital == (role == "hospital"):
            yield user


class RecoveryForm(PasswordResetForm):
    role = "user"

    def get_users(self, email):
        return matching_users(email, self.role)


class HospitalRecoveryForm(RecoveryForm):
    role = "hospital"


class RecoveryView(PasswordResetView):
    template_name = "accounts/recovery.html"
    email_template_name = "accounts/recovery_email.txt"
    subject_template_name = "accounts/recovery_subject.txt"
    form_class = RecoveryForm
    success_url = reverse_lazy("recovery_sent")
    extra_context = {"heading": "Reset your password", "role": "user"}


class HospitalRecoveryView(RecoveryView):
    form_class = HospitalRecoveryForm
    extra_context = {"heading": "Reset hospital password", "role": "hospital"}


class RecoveryConfirmView(PasswordResetConfirmView):
    template_name = "accounts/recovery.html"
    success_url = reverse_lazy("recovery_complete")
    extra_context = {"heading": "Choose a new password", "confirm": True}


class UsernameForm(forms.Form):
    email = forms.EmailField(label="Registered email address")


@never_cache
@require_http_methods(["GET", "POST"])
def forgot_username(request, role="user"):
    form = UsernameForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        for user in matching_users(email, role):
            send_mail("HemoBridge account recovery", "Your HemoBridge username is: " + user.get_username(),
                      settings.DEFAULT_FROM_EMAIL, [user.email])
        return redirect("recovery_sent")
    return render(request, "accounts/recovery.html", {"form": form, "heading": "Recover your username", "role": role})
