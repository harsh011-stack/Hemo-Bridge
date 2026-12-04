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
def user_dashboard(request):
    if not is_regular(request.user):
        return redirect("login_selection")
    return render(request, "accounts/user_portal.html", {"mode": "dashboard"})


@require_POST
def user_logout(request):
    logout(request)
    return redirect("login_selection")
