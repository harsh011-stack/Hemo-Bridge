from django.urls import path

from . import views, portal


urlpatterns = [
    path("register/", portal.register, name="hospital_register"),
    path("login/", portal.HospitalLoginView.as_view(), name="hospital_login"),
    path("portal/", portal.portal, name="hospital_portal"),
    path("logout/", portal.hospital_logout, name="hospital_logout"),

    path(
        "management/",
        views.hospital_management,
        name="hospital_management"
    ),

    path(
        "management/<int:hospital_id>/",
        views.hospital_detail,
        name="hospital_detail"
    ),

    path(
        "management/<int:hospital_id>/toggle-verification/",
        views.toggle_hospital_verification,
        name="toggle_hospital_verification"
    ),

]