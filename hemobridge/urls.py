from django.contrib import admin
from django.urls import include, path

from .views import home
from accounts.views import StaffLoginView, staff_logout
from accounts import user_views, recovery
from hospitals import portal as hospital_views
from django.views.generic import TemplateView
from .report_views import download_report
from .dashboard_views import (
    dashboard,
    dashboard_requests,
    approve_dashboard_request,
    reject_dashboard_request,
    complete_dashboard_request,
)


urlpatterns = [
    path("accounts/forgot-password/", recovery.RecoveryView.as_view(), name="user_forgot_password"),
    path("accounts/forgot-username/", recovery.forgot_username, name="user_forgot_username"),
    path("hospitals/forgot-password/", recovery.HospitalRecoveryView.as_view(), name="hospital_forgot_password"),
    path("hospitals/forgot-username/", recovery.forgot_username, {"role": "hospital"}, name="hospital_forgot_username"),
    path("accounts/recovery/sent/", TemplateView.as_view(template_name="accounts/recovery.html", extra_context={"heading": "Check your email", "notice": "If an eligible account exists, recovery instructions have been sent."}), name="recovery_sent"),
    path("accounts/recovery/confirm/<uidb64>/<token>/", recovery.RecoveryConfirmView.as_view(), name="recovery_confirm"),
    path("accounts/recovery/complete/", TemplateView.as_view(template_name="accounts/recovery.html", extra_context={"heading": "Password updated", "notice": "You can now sign in using your new password."}), name="recovery_complete"),

    path("accounts/", user_views.login_selection, name="login_selection"),
    path("accounts/register/", user_views.user_register, name="user_register"),
    path("accounts/login/", user_views.UserLoginView.as_view(), name="user_login"),
    path("accounts/dashboard/", user_views.user_dashboard, name="user_dashboard"),
    path("accounts/profile/", user_views.user_dashboard, {"page": "profile"}, name="user_profile"),
    path("accounts/donor/", user_views.user_dashboard, {"page": "donor"}, name="user_donor"),
    path("accounts/eligibility/", user_views.user_dashboard, {"page": "eligibility"}, name="user_eligibility"),
    path("accounts/password/", user_views.user_dashboard, {"page": "password"}, name="user_password"),
    path("accounts/history/", user_views.user_dashboard, {"page": "history"}, name="user_history"),
    path("accounts/logout/", user_views.user_logout, name="user_logout"),


    # Main Website
    path(
        "",
        home,
        name="home"
    ),

    path("dashboard/login/", StaffLoginView.as_view(), name="staff_login"),
    path("dashboard/logout/", staff_logout, name="staff_logout"),

    # HemoBridge Admin Dashboard
    path(
        "dashboard/",
        dashboard,
        name="dashboard"
    ),

    path("dashboard/reports/<str:report_type>/", download_report, name="download_report"),

    # Blood Request Management
    path(
        "dashboard/requests/",
        dashboard_requests,
        name="dashboard_requests"
    ),

    path(
        "dashboard/requests/<int:request_id>/approve/",
        approve_dashboard_request,
        name="approve_dashboard_request"
    ),

    path(
        "dashboard/requests/<int:request_id>/reject/",
        reject_dashboard_request,
        name="reject_dashboard_request"
    ),

    path("dashboard/requests/<int:request_id>/complete/",
         complete_dashboard_request, name="complete_dashboard_request"),

    # Django Admin
    path(
        "admin/",
        admin.site.urls
    ),

    # HemoBridge Applications
    path(
        "donors/",
        include("donors.urls")
    ),

    path(
        "bloodbank/",
        include("bloodbank.urls")
    ),

    path(
        "requests/",
        include("requests.urls")
    ),
    path("hospitals/portal/new/", hospital_views.portal, {"page": "new"}, name="hospital_new_request"),
    path("hospitals/portal/history/", hospital_views.portal, {"page": "history"}, name="hospital_history"),
    path("hospitals/portal/profile/", hospital_views.portal, {"page": "profile"}, name="hospital_profile"),
    path("hospitals/", include("hospitals.urls")),
]