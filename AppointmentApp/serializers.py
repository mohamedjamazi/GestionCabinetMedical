from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from rest_framework import serializers

from AccountApp.models import Doctor, Patient, Specialty, User

from .models import Appointment


class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = ("id", "name")


class ProfileSerializer(serializers.ModelSerializer):
    immutable_field = None

    def get_fields(self):
        fields = super().get_fields()
        if isinstance(self.instance, self.Meta.model):
            fields[self.immutable_field].read_only = True
        return fields

    def validate_username(self, value):
        existing = User.objects.filter(username=value)
        if self.instance is not None:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError("Ce nom d’utilisateur est déjà utilisé.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        profile = super().create(validated_data)
        profile.set_unusable_password()
        profile.save(update_fields=["password"])
        return profile


class DoctorSerializer(ProfileSerializer):
    immutable_field = "license_number"
    specialties = SpecialtySerializer(many=True, read_only=True)
    specialty_ids = serializers.PrimaryKeyRelatedField(
        source="specialties",
        many=True,
        queryset=Specialty.objects.all(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Doctor
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "license_number",
            "phone",
            "specialties",
            "specialty_ids",
        )
        read_only_fields = ("id",)


class PatientSerializer(ProfileSerializer):
    immutable_field = "national_id"
    class Meta:
        model = Patient
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "national_id",
            "phone",
            "birth_date",
        )
        read_only_fields = ("id",)


class AppointmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.get_full_name", read_only=True)
    patient_name = serializers.CharField(source="patient.get_full_name", read_only=True)

    class Meta:
        model = Appointment
        fields = (
            "id",
            "doctor",
            "doctor_name",
            "patient",
            "patient_name",
            "appointment_date",
            "reason",
            "prescription",
            "status",
            "duration_minutes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        instance = self.instance or Appointment()
        for field, value in attrs.items():
            setattr(instance, field, value)
        try:
            instance.full_clean()
        except ValidationError as exc:
            raise serializers.ValidationError(exc.message_dict) from exc
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.prescription:
            data["prescription"] = reverse("appointment_prescription", args=[instance.pk])
        return data
