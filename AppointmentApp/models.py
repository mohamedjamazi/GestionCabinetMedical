from datetime import datetime

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "En attente"
        CONFIRMED = "CONFIRMED", "Confirmé"
        CANCELLED = "CANCELLED", "Annulé"

    doctor = models.ForeignKey(
        "AccountApp.Doctor",
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    patient = models.ForeignKey(
        "AccountApp.Patient",
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    appointment_date = models.DateTimeField()
    reason = models.TextField()

    prescription = models.FileField(
        upload_to="prescriptions/",
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )

    status = models.CharField(
        max_length=9,
        choices=Status.choices,
        default=Status.PENDING,
    )
    duration_minutes = models.PositiveIntegerField(default=30)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)



    class Meta:
        ordering = ["appointment_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "appointment_date"],
                name="unique_doctor_appointment_date",
                violation_error_message=(
                    "Ce médecin a déjà un rendez-vous à cette date et à cette heure."
                ),
            ),
        ]

    def clean(self):
        super().clean()
        date = self.appointment_date

        if not isinstance(date, datetime):
            return

        if timezone.is_naive(date):
            date = timezone.make_aware(date, timezone.get_default_timezone())

        if date > timezone.now():
            return

        if not self._state.adding:
            previous_date = (
                Appointment.objects.filter(pk=self.pk)
                .values_list("appointment_date", flat=True)
                .first()
            )
            if previous_date == date:
                return

        raise ValidationError({
            "appointment_date": "La date et l’heure doivent être dans le futur.",
        })

    def __str__(self):
        date = self.appointment_date
        participants = f"{self.patient} - {self.doctor}"
        if date is None:
            return participants
        if timezone.is_aware(date):
            date = timezone.localtime(date)
        return f"{participants} ({date:%d/%m/%Y %H:%M})"
