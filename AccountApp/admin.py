from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm

from AppointmentApp.admin import AppointmentInline

from .forms import DoctorCreationForm, PatientCreationForm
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


class ProfileAdmin(UserAdmin):
    """UserAdmin commun aux médecins et patients : mot de passe toujours haché."""

    immutable_field = None

    def get_readonly_fields(self, request, obj=None):
        fields = [self.immutable_field] if obj else []
        if not request.user.is_superuser:
            # Seul un superutilisateur peut accorder des droits.
            fields += ["is_staff", "is_superuser", "groups", "user_permissions"]
        return fields


@admin.register(Doctor)
class DoctorAdmin(ProfileAdmin):
    immutable_field = "license_number"
    add_form = DoctorCreationForm
    add_fieldsets = (
        (None, {"fields": ("username", "license_number", "phone", "password1", "password2")}),
    )
    fieldsets = UserAdmin.fieldsets + (
        ("Médecin", {"fields": ("license_number", "phone", "specialties")}),
    )
    list_display = ("last_name", "first_name", "license_number", "phone")
    list_display_links = ("last_name", "first_name", "license_number")
    search_fields = ("license_number", "last_name", "first_name", "username")
    ordering = ("last_name", "first_name")
    list_filter = ("specialties",)
    filter_horizontal = ("specialties",)


class PatientAdmin(ProfileAdmin):
    immutable_field = "national_id"
    add_form = PatientCreationForm
    add_fieldsets = (
        (None, {"fields": (
            "username", "first_name", "last_name", "email",
            "national_id", "phone", "birth_date", "password1", "password2",
        )}),
    )
    fieldsets = UserAdmin.fieldsets + (
        ("Patient", {"fields": ("national_id", "phone", "birth_date")}),
    )
    list_display = ("last_name", "first_name", "national_id", "phone", "birth_date")
    search_fields = ("last_name", "first_name", "national_id", "username")
    ordering = ("last_name", "first_name")
    list_filter = ()
    inlines = [AppointmentInline]


admin.site.register(Patient, PatientAdmin)
