
from django.urls import path
from . import views

urlpatterns = [
    path(
        "register/",
        views.donor_register,
        name="donor_register"
    ),

    path(
        "success/",
        views.donor_success,
        name="donor_success"
    ),

    path(
        "management/",
        views.donor_management,
        name="donor_management"
    ),

    path(
        "edit/<int:donor_id>/",
        views.edit_donor,
        name="edit_donor"
    ),

    path(
        "delete/<int:donor_id>/",
        views.delete_donor,
        name="delete_donor"
    ),
    path(
    "donation-history/",
    views.donation_history,
    name="donation_history"
    ),
    path(
    "donation-history/<int:donor_id>/",
    views.donor_donation_history,
    name="donor_donation_history"
    ),
]
