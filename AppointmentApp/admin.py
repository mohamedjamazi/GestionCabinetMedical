from datetime import timedelta

from django.contrib import admin, messages
from django.db.models import Sum
from django.utils import timezone

from .models import Appointment


class AppointmentInline(admin.TabularInline):
    model = Appointment
    extra = 0
    can_delete = False
    show_change_link = True
    readonly_fields = ('doctor', 'appointment_date', 'duration_minutes', 'status', 'reason')
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False


class DateRangeFilter(admin.SimpleListFilter):
    title = "Date du rendez-vous"
    parameter_name = "periode"
    template = "admin/appointment_date_filter.html"

    def lookups(self, request, model_admin):
        return (
            ("today", "Aujourd'hui"),
            ("week", "Cette semaine"),
            ("upcoming", "À venir"),
        )

    def queryset(self, request, queryset):
        now = timezone.now()
        today = timezone.localdate(now)

        if self.value() == "today":
            return queryset.filter(appointment_date__date=today)

        if self.value() == "week":
            monday = today - timedelta(days=today.weekday())
            return queryset.filter(
                appointment_date__date__gte=monday,
                appointment_date__date__lt=monday + timedelta(days=7),
            )

        if self.value() == "upcoming":
            return queryset.filter(appointment_date__gte=now)

        return queryset


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "appointment_date",
        "doctor",
        "patient",
        "duration_minutes",
        "status",
        "doctor_confirmed_minutes_today",
    )
    list_per_page = 20
    list_filter = ("status", "doctor", DateRangeFilter)
    search_fields = (
        "doctor__username",
        "doctor__first_name",
        "doctor__last_name",
        "doctor__license_number",
        "patient__username",
        "patient__first_name",
        "patient__last_name",
        "patient__national_id",
        "reason",
    )
    autocomplete_fields = ("doctor", "patient")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "appointment_date"
    ordering = ("-appointment_date",)
    fieldsets = (
        ("Participants", {"fields": ("doctor", "patient")}),
        ("Planification", {"fields": ("appointment_date", "duration_minutes", "status")}),
        ("Dossier", {"fields": ("reason", "prescription")}),
        ("Suivi", {"fields": ("created_at", "updated_at")}),
    )
    actions = ("confirm_appointments", "cancel_appointments")

    @admin.display(description="Minutes confirmées du médecin aujourd'hui")
    def doctor_confirmed_minutes_today(self, obj):
        return Appointment.objects.filter(
            doctor_id=obj.doctor_id,
            status=Appointment.Status.CONFIRMED,
            appointment_date__date=timezone.localdate(),
        ).aggregate(total=Sum("duration_minutes"))["total"] or 0

    @admin.action(permissions=["change"], description="Confirmer les rendez-vous sélectionnés")
    def confirm_appointments(self, request, queryset):
        count = queryset.update(status=Appointment.Status.CONFIRMED, updated_at=timezone.now())
        self.message_user(request, f"Rendez-vous confirmés : {count}", messages.SUCCESS)

    @admin.action(permissions=["change"], description="Annuler les rendez-vous sélectionnés")
    def cancel_appointments(self, request, queryset):
        count = queryset.update(status=Appointment.Status.CANCELLED, updated_at=timezone.now())
        self.message_user(request, f"Rendez-vous annulés : {count}", messages.SUCCESS)
