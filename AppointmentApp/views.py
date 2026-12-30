from functools import cached_property

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from AccountApp.access import StaffPermissionMixin
from AccountApp.models import Patient

from .forms import AppointmentForm, AppointmentUpdateForm
from .models import Appointment


STATUSES = {
    "en-attente": Appointment.Status.PENDING,
    "confirme": Appointment.Status.CONFIRMED,
    "annule": Appointment.Status.CANCELLED,
}


def welcome(request):
    return render(request, "welcome.html")


class AppointmentListView(StaffPermissionMixin, ListView):
    permission_required = "AppointmentApp.view_appointment"
    queryset = Appointment.objects.select_related("doctor", "patient")
    template_name = "appointment/list.html"
    context_object_name = "appointments"


class AppointmentDetailView(StaffPermissionMixin, DetailView):
    permission_required = "AppointmentApp.view_appointment"
    queryset = Appointment.objects.select_related("doctor", "patient")
    template_name = "appointment/detail.html"
    context_object_name = "rdv"


@staff_member_required
@permission_required("AppointmentApp.view_appointment", raise_exception=True)
def appointments_by_status(request, status):
    appointments = Appointment.objects.filter(status=STATUSES[status]).select_related("doctor", "patient")
    return render(request, "appointment/list.html", {"appointments": appointments, "status": STATUSES[status].label})


@staff_member_required
@permission_required("AppointmentApp.view_appointment", raise_exception=True)
def mes_rdv(request, patient_id):
    patient = get_object_or_404(Patient, pk=patient_id)
    appointments = patient.appointments.select_related("doctor", "patient").order_by("appointment_date")
    return render(request, "appointment/list.html", {"patient": patient, "appointments": appointments})


@staff_member_required
@permission_required("AppointmentApp.view_appointment", raise_exception=True)
def detail_rdv(request, patient_id, rdv_id):
    rdv = get_object_or_404(
        Appointment.objects.select_related("doctor", "patient"), pk=rdv_id, patient_id=patient_id
    )
    return render(request, "appointment/detail.html", {"rdv": rdv, "patient": rdv.patient})


@login_required
def prescription(request, pk=None, filename=None):
    """Accessible au patient et au médecin du rendez-vous, et au personnel autorisé."""
    lookup = {"pk": pk} if pk is not None else {"prescription": f"prescriptions/{filename}"}
    rdv = Appointment.objects.filter(**lookup).first()
    user = request.user
    is_participant = rdv is not None and user.pk in (rdv.patient_id, rdv.doctor_id)
    if not is_participant and not (user.is_staff and user.has_perm("AppointmentApp.view_appointment")):
        raise PermissionDenied
    if rdv is None or not rdv.prescription:
        raise Http404
    file = rdv.prescription
    try:
        return FileResponse(file.open("rb"), content_type="application/pdf", as_attachment=True)
    except FileNotFoundError as exc:
        raise Http404 from exc


class PatientAppointmentMixin:
    @cached_property
    def patient(self):
        return get_object_or_404(Patient, pk=self.kwargs["patient_id"])

    def get_back_url(self):
        return reverse("mes_rdv", args=[self.patient.pk])

    def get_context_data(self, **kwargs):
        return super().get_context_data(patient=self.patient, back_url=self.get_back_url(), **kwargs)

    def get_success_url(self):
        return self.get_back_url()


class AppointmentFormMixin(PatientAppointmentMixin):
    template_name = "crud/form.html"

    def form_valid(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            if not Appointment.objects.filter(
                doctor=form.instance.doctor, appointment_date=form.instance.appointment_date
            ).exclude(pk=form.instance.pk).exists():
                raise
            form.add_error("appointment_date", "Ce créneau est déjà réservé pour ce médecin.")
            return self.form_invalid(form)


class AppointmentCreateBase(AppointmentFormMixin, CreateView):
    model = Appointment
    form_class = AppointmentForm
    extra_context = {"title": "Prendre un rendez-vous"}

    def form_valid(self, form):
        form.instance.patient = self.patient
        return super().form_valid(form)


class PrendreRdv(StaffPermissionMixin, AppointmentCreateBase):
    permission_required = "AppointmentApp.add_appointment"


class AppointmentUpdateBase(AppointmentFormMixin, UpdateView):
    model = Appointment
    form_class = AppointmentUpdateForm
    extra_context = {"title": "Modifier le rendez-vous"}

    def get_queryset(self):
        queryset = Appointment.objects.filter(patient=self.patient, status=Appointment.Status.PENDING)
        if self.request.method == "POST":
            return queryset.select_for_update()
        return queryset

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class UpdateRdv(StaffPermissionMixin, AppointmentUpdateBase):
    permission_required = "AppointmentApp.change_appointment"


class DeleteRdv(StaffPermissionMixin, PatientAppointmentMixin, DeleteView):
    permission_required = "AppointmentApp.delete_appointment"
    model = Appointment
    template_name = "crud/confirm_delete.html"
    success_url = reverse_lazy("patients_list")
    extra_context = {"title": "Supprimer le rendez-vous"}

    def get_queryset(self):
        return Appointment.objects.filter(patient=self.patient)

    def get_success_url(self):
        return self.success_url


def cancel_appointment(rdv):
    Appointment.objects.filter(pk=rdv.pk).exclude(status=Appointment.Status.CANCELLED).update(
        status=Appointment.Status.CANCELLED, updated_at=timezone.now()
    )


@require_POST
@staff_member_required
@permission_required("AppointmentApp.change_appointment", raise_exception=True)
def cancel_rdv(request, patient_id, pk):
    cancel_appointment(get_object_or_404(Appointment, pk=pk, patient_id=patient_id))
    return redirect("mes_rdv", patient_id=patient_id)
