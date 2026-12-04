from django.contrib import admin
from django.urls import include, path

from .views import home
from accounts.views import StaffLoginView, staff_logout
from accounts import user_views
from .report_views import download_report
from .dashboard_views import (
    dashboard,
    dashboard_requests,
    approve_dashboard_request,
    reject_dashboard_request,
    complete_dashboard_request,
)


urlpatterns = [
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
    path("hospitals/", include("hospitals.urls")),
]