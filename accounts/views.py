from django.contrib.auth import logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST


class StaffAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError("This login is restricted to administrators.", code="not_staff")


class StaffLoginView(LoginView):
    template_name = "accounts/staff_login.html"
    authentication_form = StaffAuthenticationForm
    next_page = reverse_lazy("dashboard")


@require_POST
def staff_logout(request):
    logout(request)
    return redirect("staff_login")
