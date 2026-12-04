
from django import forms
from .models import Donor, DonationHistory


# --------------------------------------------------
# DONOR REGISTRATION AND EDIT FORM
# --------------------------------------------------

class DonorForm(forms.ModelForm):

    class Meta:
        model = Donor

        fields = [
            "name",
            "email",
            "phone",
            "date_of_birth",
            "gender",
            "blood_group",
            "address",
            "city",
            "last_donation_date",
            "is_available",
        ]

        widgets = {
            "date_of_birth": forms.DateInput(
                attrs={"type": "date"}
            ),

            "last_donation_date": forms.DateInput(
                attrs={"type": "date"}
            ),

            "address": forms.Textarea(
                attrs={"rows": 3}
            ),
        }

    # Validate Donor Name
    def clean_name(self):
        name = self.cleaned_data.get("name")

        if len(name.strip()) < 3:
            raise forms.ValidationError(
                "Name must contain at least 3 characters."
            )

        return name.strip()

    # Validate Phone Number
    def clean_phone(self):
        phone = self.cleaned_data.get("phone")

        if not phone.isdigit():
            raise forms.ValidationError(
                "Phone number must contain only digits."
            )

        if len(phone) != 10:
            raise forms.ValidationError(
                "Phone number must contain exactly 10 digits."
            )

        return phone

    # Validate Date of Birth
    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")

        from datetime import date

        if dob and dob > date.today():
            raise forms.ValidationError(
                "Date of birth cannot be in the future."
            )

        return dob

    # Validate Last Donation Date
    def clean_last_donation_date(self):
        donation_date = self.cleaned_data.get(
            "last_donation_date"
        )

        from datetime import date

        if donation_date and donation_date > date.today():
            raise forms.ValidationError(
                "Last donation date cannot be in the future."
            )

        return donation_date


# --------------------------------------------------
# DONATION HISTORY FORM
# --------------------------------------------------

class DonationHistoryForm(forms.ModelForm):

    class Meta:
        model = DonationHistory

        fields = [
            "donor",
            "donation_date",
            "units_donated",
            "donation_location",
            "notes",
        ]

        widgets = {
            "donation_date": forms.DateInput(
                attrs={"type": "date"}
            ),

            "donation_location": forms.TextInput(
                attrs={
                    "placeholder": "Donation center / hospital"
                }
            ),

            "notes": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Additional notes"
                }
            ),
        }

    # Validate Donation Date
    def clean_donation_date(self):
        donation_date = self.cleaned_data.get(
            "donation_date"
        )

        from datetime import date

        if donation_date and donation_date > date.today():
            raise forms.ValidationError(
                "Donation date cannot be in the future."
            )

        return donation_date

    # Validate Units Donated
    def clean_units_donated(self):
        units = self.cleaned_data.get("units_donated")

        if units is not None and units <= 0:
            raise forms.ValidationError(
                "Units donated must be greater than zero."
            )

        return units
