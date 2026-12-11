from rest_framework import viewsets
from rest_framework.permissions import DjangoModelPermissions

from AccountApp.models import Doctor, Patient, Specialty

from .models import Appointment
from .serializers import (
    AppointmentSerializer,
    DoctorSerializer,
    PatientSerializer,
    SpecialtySerializer,
)


class MedicalModelPermissions(DjangoModelPermissions):
    perms_map = {
        **DjangoModelPermissions.perms_map,
        "GET": ["%(app_label)s.view_%(model_name)s"],
        "HEAD": ["%(app_label)s.view_%(model_name)s"],
    }


class MedicalModelViewSet(viewsets.ModelViewSet):
    permission_classes = (MedicalModelPermissions,)


class SpecialtyViewSet(MedicalModelViewSet):
    queryset = Specialty.objects.all().order_by("name")
    serializer_class = SpecialtySerializer
    search_fields = ("name",)


class DoctorViewSet(MedicalModelViewSet):
    queryset = Doctor.objects.prefetch_related("specialties").all().order_by("username")
    serializer_class = DoctorSerializer
    search_fields = ("username", "first_name", "last_name", "license_number")


class PatientViewSet(MedicalModelViewSet):
    queryset = Patient.objects.all().order_by("username")
    serializer_class = PatientSerializer
    search_fields = ("username", "first_name", "last_name", "national_id")


class AppointmentViewSet(MedicalModelViewSet):
    queryset = Appointment.objects.select_related("doctor", "patient").all()
    serializer_class = AppointmentSerializer
    filterset_fields = ("doctor", "patient", "status")
    search_fields = ("reason", "doctor__username", "patient__username")
