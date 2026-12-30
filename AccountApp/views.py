from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .access import StaffPermissionMixin
from .forms import DoctorForm, PatientCreationForm, PatientForm
from .models import Doctor, Patient, Specialty


def bonjour(request, classe):
    return HttpResponse(f"Bonjour {classe}", content_type="text/plain; charset=utf-8")


class RegisterView(CreateView):
    """Inscription publique : crée uniquement un compte patient."""

    form_class = PatientCreationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Votre compte a été créé. Vous pouvez vous connecter.")
        return response


def doctors_list(request):
    doctors = Doctor.objects.prefetch_related("specialties").order_by("username")
    return render(request, "doctor/doctors_list.html", {"doctors": doctors})


class DoctorListView(ListView):
    queryset = Doctor.objects.prefetch_related("specialties").order_by("username")
    template_name = "doctor/doctors_list.html"
    context_object_name = "doctors"


@staff_member_required
@permission_required("AccountApp.view_patient", raise_exception=True)
def patients_list(request):
    patients = Patient.objects.order_by("username")
    return render(request, "patient/patients_list.html", {"patients": patients})


def doctor_details(request, doctor_id):
    doctor = get_object_or_404(Doctor.objects.prefetch_related("specialties"), pk=doctor_id)
    context = {"doctor": doctor}
    if request.user.is_staff and request.user.has_perms(("AccountApp.view_patient", "AppointmentApp.view_appointment")):
        context["appointments"] = doctor.appointments.select_related("patient")
    return render(request, "doctor/doctor_detail.html", context)


class DoctorCreateView(StaffPermissionMixin, CreateView):
    permission_required = "AccountApp.add_doctor"
    model = Doctor
    form_class = DoctorForm
    template_name = "doctor/doctor_form.html"
    success_url = reverse_lazy("doctors_list")
    extra_context = {"title": "Ajouter un médecin", "back_url": success_url}


class DoctorUpdateView(StaffPermissionMixin, UpdateView):
    permission_required = "AccountApp.change_doctor"
    model = Doctor
    form_class = DoctorForm
    template_name = "doctor/doctor_form.html"
    success_url = reverse_lazy("doctors_list")
    extra_context = {"title": "Modifier un médecin", "back_url": success_url}


class DoctorDeleteView(StaffPermissionMixin, DeleteView):
    permission_required = "AccountApp.delete_doctor"
    model = Doctor
    template_name = "crud/confirm_delete.html"
    success_url = reverse_lazy("doctors_list")
    extra_context = {"title": "Supprimer un médecin", "back_url": success_url, "has_appointments": True}


class PatientDetailView(StaffPermissionMixin, DetailView):
    permission_required = "AccountApp.view_patient"
    model = Patient
    template_name = "patient/patient_detail.html"


class PatientCreateView(StaffPermissionMixin, CreateView):
    permission_required = "AccountApp.add_patient"
    model = Patient
    form_class = PatientForm
    template_name = "crud/form.html"
    success_url = reverse_lazy("patients_list")
    extra_context = {"title": "Ajouter un patient", "back_url": success_url}


class PatientUpdateView(StaffPermissionMixin, UpdateView):
    permission_required = "AccountApp.change_patient"
    model = Patient
    form_class = PatientForm
    template_name = "crud/form.html"
    success_url = reverse_lazy("patients_list")
    extra_context = {"title": "Modifier un patient", "back_url": success_url}


class PatientDeleteView(StaffPermissionMixin, DeleteView):
    permission_required = "AccountApp.delete_patient"
    model = Patient
    template_name = "crud/confirm_delete.html"
    success_url = reverse_lazy("patients_list")
    extra_context = {"title": "Supprimer un patient", "back_url": success_url, "has_appointments": True}


class SpecialtyListView(ListView):
    queryset = Specialty.objects.order_by("name")
    template_name = "specialty/specialties_list.html"


class SpecialtyDetailView(DetailView):
    model = Specialty
    template_name = "specialty/specialty_detail.html"


class SpecialtyCreateView(StaffPermissionMixin, CreateView):
    permission_required = "AccountApp.add_specialty"
    model = Specialty
    fields = ("name",)
    template_name = "crud/form.html"
    success_url = reverse_lazy("specialties_list")
    extra_context = {"title": "Ajouter une spécialité", "back_url": success_url}


class SpecialtyUpdateView(StaffPermissionMixin, UpdateView):
    permission_required = "AccountApp.change_specialty"
    model = Specialty
    fields = ("name",)
    template_name = "crud/form.html"
    success_url = reverse_lazy("specialties_list")
    extra_context = {"title": "Modifier une spécialité", "back_url": success_url}


class SpecialtyDeleteView(StaffPermissionMixin, DeleteView):
    permission_required = "AccountApp.delete_specialty"
    model = Specialty
    template_name = "crud/confirm_delete.html"
    success_url = reverse_lazy("specialties_list")
    extra_context = {"title": "Supprimer une spécialité", "back_url": success_url}
