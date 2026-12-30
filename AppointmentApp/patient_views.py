"""Espace du patient connecté.

Les vues homonymes de views.py servent au personnel, qui choisit le patient par l'URL ;
ici le patient est toujours request.user.patient.
"""
from functools import cached_property

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import DetailView, ListView, View

from AccountApp.models import Specialty

from .models import Appointment
from .views import AppointmentCreateBase, AppointmentUpdateBase, cancel_appointment


class PatientRequiredMixin(LoginRequiredMixin):
    """Anonyme : redirection vers le login. Connecté sans fiche patient : 403."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not hasattr(request.user, "patient"):
            return HttpResponseForbidden("Cette page est réservée aux patients.")
        return super().dispatch(request, *args, **kwargs)

    @cached_property
    def patient(self):
        return self.request.user.patient

    def get_back_url(self):
        return reverse("my_appointments")

    def get_queryset(self):
        return Appointment.objects.filter(patient=self.patient).select_related("doctor", "patient")


class MesRdv(PatientRequiredMixin, ListView):
    template_name = "appointment/my_list.html"
    context_object_name = "appointments"

    def get_queryset(self):
        return super().get_queryset().order_by("appointment_date")


class DetailRdv(PatientRequiredMixin, DetailView):
    template_name = "appointment/detail.html"
    context_object_name = "rdv"

    def get_context_data(self, **kwargs):
        return super().get_context_data(back_url=self.get_back_url(), **kwargs)


class PrendreRdv(PatientRequiredMixin, AppointmentCreateBase):
    template_name = "appointment/my_form.html"

    @cached_property
    def specialty(self):
        value = self.request.GET.get("specialty", "")
        return Specialty.objects.filter(pk=value).first() if value.isdecimal() else None

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "specialty": self.specialty}

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            specialties=Specialty.objects.order_by("name"), selected_specialty=self.specialty, **kwargs
        )


class UpdateRdv(PatientRequiredMixin, AppointmentUpdateBase):
    def get_queryset(self):
        # Le filtre « patient + en attente » (et le verrou) vient de AppointmentUpdateBase.
        return AppointmentUpdateBase.get_queryset(self)


class AnnulerRdv(PatientRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        cancel_appointment(get_object_or_404(self.get_queryset(), pk=pk))
        return redirect("my_appointments")
