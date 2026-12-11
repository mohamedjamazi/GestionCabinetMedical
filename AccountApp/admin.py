from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm

from AppointmentApp.admin import AppointmentInline

from .models import Doctor, Patient, Specialty, User


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)
    list_filter = ("name",)


@admin.register(User)
class CustomAdmin(UserAdmin):
    add_form = UserCreationForm
    add_form_template = None
    add_fieldsets = (
        (None, {"fields": ("username", "password1", "password2")}),
        ("Informations", {"fields": ("first_name", "last_name", "email")}),
    )


class ProfileAdmin(admin.ModelAdmin):
    account_fieldset = ("Compte", {"fields": ("username", "first_name", "last_name", "email")})

    def save_model(self, request, obj, form, change):
        if not change:
            obj.set_unusable_password()
        super().save_model(request, obj, form, change)


@admin.register(Doctor)
class DoctorAdmin(ProfileAdmin):
    list_display = ("last_name", "first_name", "license_number", "phone")
    search_fields = ("license_number", "last_name", "first_name", "username")
    ordering = ("last_name", "first_name")
    list_filter = ("specialties",)
    filter_horizontal = ("specialties",)

    def get_readonly_fields(self, request, obj=None):
        return ("license_number",) if obj else ()

    doctor_fieldset = (
        ("Médecin", {"fields": ("license_number", "phone", "specialties")}),
    )
    fieldsets = (ProfileAdmin.account_fieldset,) + doctor_fieldset


@admin.register(Patient)
class PatientAdmin(ProfileAdmin):
    list_display = ("last_name", "first_name", "national_id", "phone", "birth_date")
    search_fields = ("last_name", "first_name", "national_id", "username")
    ordering = ("last_name", "first_name")
    inlines = (AppointmentInline,)

    def get_readonly_fields(self, request, obj=None):
        return ("national_id",) if obj else ()

    patient_fieldset = (
        ("Patient", {"fields": ("national_id", "phone", "birth_date")}),
    )
    fieldsets = (ProfileAdmin.account_fieldset,) + patient_fieldset
