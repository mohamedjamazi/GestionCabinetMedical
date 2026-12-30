from django import forms

from .models import Appointment


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ("doctor", "appointment_date", "reason")
        widgets = {
            "appointment_date": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S",
                attrs={"type": "datetime-local", "step": "1"},
            ),
        }

    def __init__(self, *args, specialty=None, **kwargs):
        super().__init__(*args, **kwargs)
        if specialty is not None:
            self.fields["doctor"].queryset = specialty.doctors.all()

    def clean(self):
        cleaned = super().clean()
        date = cleaned.get("appointment_date")
        doctor = cleaned.get("doctor") or getattr(self.instance, "doctor", None)
        if date and doctor and Appointment.objects.filter(
            doctor=doctor, appointment_date=date
        ).exclude(pk=self.instance.pk).exists():
            self.add_error("appointment_date", "Ce médecin a déjà un rendez-vous à cette date et à cette heure.")
        return cleaned


class AppointmentUpdateForm(AppointmentForm):
    class Meta(AppointmentForm.Meta):
        fields = ("appointment_date", "reason")
