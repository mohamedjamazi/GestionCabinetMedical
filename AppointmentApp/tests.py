from datetime import date, timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AccountApp.models import Doctor, Patient, User

from .models import Appointment


class AppointmentCRUDTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser("admin", password="unused-test-password")
        cls.doctor = Doctor.objects.create(username="doc", license_number="123456", phone="22123456")
        cls.patient = Patient.objects.create(username="patient", national_id="12345678", phone="22123457", birth_date=date(2000, 1, 1))
        cls.other_patient = Patient.objects.create(username="other", national_id="12345679", phone="22123458", birth_date=date(2000, 1, 1))

    def test_appointment_workflow(self):
        self.client.force_login(self.admin)
        patient_id = self.patient.pk
        create_url = reverse("appointment_create", args=[patient_id])
        patient_url = reverse("mes_rdv", args=[patient_id])
        date_input = (timezone.localtime() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        post = {"doctor": self.doctor.pk, "appointment_date": date_input, "reason": "Consultation TP",
                "patient": self.other_patient.pk, "status": Appointment.Status.CONFIRMED}
        self.assertRedirects(self.client.post(create_url, post), patient_url)
        rdv = Appointment.objects.get()
        self.assertEqual((rdv.patient, rdv.status, rdv.duration_minutes), (self.patient, Appointment.Status.PENDING, 30))
        self.assertContains(self.client.get(reverse("detail_rdv", args=[patient_id, rdv.pk])), "Aucune ordonnance")
        self.assertEqual(self.client.get(reverse("detail_rdv", args=[self.other_patient.pk, rdv.pk])).status_code, 404)
        self.assertContains(self.client.get(reverse("appointment_detail", args=[rdv.pk])), "Consultation TP")
        self.assertContains(self.client.get(reverse("appointments_by_status", args=["en-attente"])), "En attente")
        for path in ("inconnu/", "Confirme/", "confirme/extra/", "confirmetruc/"):
            self.assertEqual(self.client.get(f"/rdv/rendez-vous/{path}").status_code, 404)
        self.assertContains(self.client.post(create_url, post), "déjà un rendez-vous")
        update_url = reverse("appointment_update", args=[patient_id, rdv.pk])
        self.assertRedirects(self.client.post(update_url, {**post, "reason": "Motif modifié"}), patient_url)
        rdv.refresh_from_db()
        self.assertEqual(rdv.reason, "Motif modifié")
        cancel_url = reverse("appointment_cancel", args=[patient_id, rdv.pk])
        self.assertEqual(self.client.get(cancel_url).status_code, 405)
        self.assertRedirects(self.client.post(cancel_url), patient_url)
        rdv.refresh_from_db()
        self.assertEqual(rdv.status, Appointment.Status.CANCELLED)
        self.assertEqual(self.client.get(update_url).status_code, 404)
        self.assertContains(self.client.get(patient_url), "disabled")
        delete_url = reverse("appointment_delete", args=[patient_id, rdv.pk])
        self.assertContains(self.client.get(delete_url), "Confirmer la suppression")
        self.assertRedirects(self.client.post(delete_url), reverse("patients_list"))
        self.assertFalse(Appointment.objects.exists())

    def test_secretary_permissions_and_private_api(self):
        self.assertEqual(self.client.get(reverse("api-root")).status_code, 200)
        self.assertEqual(self.client.get(reverse("appointment-list")).status_code, 403)
        call_command("donnees_demo", verbosity=0)
        call_command("donnees_demo", verbosity=0)
        self.assertEqual(Appointment.objects.count(), 10)
        secretary = User.objects.get(username="secretaire1")
        self.client.force_login(secretary)
        self.assertContains(self.client.get(reverse("appointments_list")), "Rendez-vous")
        self.assertEqual(self.client.get(reverse("admin:AppointmentApp_appointment_changelist")).status_code, 200)
        rdv = Appointment.objects.first()
        self.assertEqual(self.client.get(reverse("appointment_delete", args=[rdv.patient_id, rdv.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("doctor_create")).status_code, 403)
