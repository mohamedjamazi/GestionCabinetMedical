from datetime import date, timedelta

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from AccountApp.models import Doctor, Patient, Specialty, User
from AppointmentApp.models import Appointment


class Command(BaseCommand):
    help = "Ajoute les données fictives du TP et configure le rôle Secrétaires."

    @transaction.atomic
    def handle(self, *args, **options):
        names = ("Cardiologie", "Dermatologie", "Pédiatrie", "Neurologie", "Ophtalmologie")
        doctors, patients = [], []
        people = (("Mohamed", "Jamazi"), ("Amine", "Exemple"), ("Nour", "Exemple"), ("Mariem", "Exemple"), ("Sami", "Exemple"))
        for index, ((first_name, last_name), name) in enumerate(zip(people, names), start=1):
            specialty = Specialty.objects.filter(name__iexact=name).first()
            if specialty is None:
                specialty = Specialty.objects.create(name=name)
            identity = {"first_name": first_name, "last_name": last_name}
            doctor = self.profile(
                Doctor, f"tp_medecin_{index}", **identity,
                license_number=f"9810{index:02}", phone=f"22100{index:03}",
            )
            doctor.specialties.add(specialty)
            doctors.append(doctor)
            patients.append(self.profile(
                Patient, f"tp_patient_{index}", **identity, national_id=f"98100{index:03}",
                phone=f"23100{index:03}", birth_date=date(1995 + index, 1, 10 + index),
            ))

        now = timezone.localtime().replace(hour=9, minute=0, second=0, microsecond=0)
        statuses = tuple(Appointment.Status)
        for index, doctor in enumerate(doctors):
            for slot in range(2):
                reason = f"Consultation fictive TP {index + 1}.{slot + 1}"
                patient = patients[(index + slot) % len(patients)]
                if Appointment.objects.filter(doctor=doctor, patient=patient, reason=reason).exists():
                    continue
                when = now + timedelta(days=index + 1, hours=slot)
                while Appointment.objects.filter(doctor=doctor, appointment_date=when).exists():
                    when += timedelta(minutes=30)
                rdv = Appointment(
                    doctor=doctor, patient=patient, reason=reason, appointment_date=when,
                    status=statuses[(index + slot) % len(statuses)],
                )
                rdv.full_clean()
                rdv.save()

        group, _ = Group.objects.get_or_create(name="Secrétaires")
        group.permissions.set(Permission.objects.filter(
            Q(content_type__app_label="AppointmentApp", codename__in=("view_appointment", "add_appointment", "change_appointment"))
            | Q(content_type__app_label="AccountApp", codename__in=("view_doctor", "view_patient", "view_specialty"))
        ))
        secretary, created = User.objects.get_or_create(username="secretaire1", defaults={"is_staff": True})
        if created:
            secretary.set_unusable_password()
            secretary.save(update_fields=("password",))
        if secretary.is_superuser or not secretary.is_staff:
            raise CommandError("Le compte secretaire1 existe avec un profil incompatible.")
        secretary.groups.add(group)
        self.stdout.write(self.style.SUCCESS("Démonstration prête : 5 médecins, 5 patients, 5 spécialités et 10 rendez-vous."))
        self.stdout.write("Pour activer la connexion : python manage.py changepassword secretaire1")

    def profile(self, model, username, **fields):
        profile = model.objects.filter(username=username).first()
        if profile is None:
            profile = model(username=username, is_active=False, **fields)
            profile.set_unusable_password()
            profile.full_clean()
            profile.save()
        return profile
