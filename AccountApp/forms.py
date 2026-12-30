from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Doctor, Patient


class PatientCreationForm(UserCreationForm):
    """Inscription d'un patient avec mot de passe (site et administration)."""

    class Meta(UserCreationForm.Meta):
        model = Patient
        fields = ("username", "first_name", "last_name", "email", "national_id", "phone", "birth_date")
        widgets = {"birth_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}


class DoctorCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Doctor
        fields = ("username", "license_number", "phone")


class AccountProfileForm(forms.ModelForm):
    immutable_field = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance._state.adding:
            self.fields[self.immutable_field].disabled = True

    def save(self, commit=True):
        profile = super().save(commit=False)
        if profile._state.adding:
            profile.set_unusable_password()
        if commit:
            with transaction.atomic():
                profile.save()
                self.save_m2m()
        return profile


class DoctorForm(AccountProfileForm):
    immutable_field = "license_number"

    class Meta:
        model = Doctor
        fields = ("username", "first_name", "last_name", "email", "license_number", "phone", "specialties")


class PatientForm(AccountProfileForm):
    immutable_field = "national_id"

    class Meta:
        model = Patient
        fields = ("username", "first_name", "last_name", "email", "national_id", "phone", "birth_date")
        widgets = {"birth_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}
