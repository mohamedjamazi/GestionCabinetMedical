from django.test import TestCase
from django.urls import reverse

from .models import Doctor, Patient, Specialty, User


class AccountCRUDTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("admin", password="unused-test-password"))

    def test_doctor_crud_preserves_license_and_specialties(self):
        specialty = Specialty.objects.create(name="Cardiologie")
        data = {
            "username": "doctor", "first_name": "Mohamed", "last_name": "Jamazi",
            "license_number": "123456", "phone": "22123456", "specialties": [specialty.pk],
        }
        self.assertRedirects(self.client.post(reverse("doctor_create"), data), reverse("doctors_list"))
        doctor = Doctor.objects.get()
        self.assertFalse(doctor.has_usable_password())
        self.assertEqual(doctor.specialties.get(), specialty)
        self.assertContains(self.client.get(reverse("doctor_details", args=[doctor.pk])), "Cardiologie")
        self.assertRedirects(self.client.post(reverse("doctor_update", args=[doctor.pk]), {
            **data, "license_number": "654321", "phone": "22123457",
        }), reverse("doctors_list"))
        doctor.refresh_from_db()
        self.assertEqual((doctor.license_number, doctor.phone), ("123456", "22123457"))
        delete_url = reverse("doctor_delete", args=[doctor.pk])
        self.assertContains(self.client.get(delete_url), "Confirmer la suppression")
        self.assertRedirects(self.client.post(delete_url), reverse("doctors_list"))
        self.assertFalse(Doctor.objects.exists())

    def test_patient_crud_preserves_national_id(self):
        data = {
            "username": "patient", "first_name": "Mohamed", "last_name": "Jamazi",
            "national_id": "12345678", "phone": "22123456", "birth_date": "2000-06-10",
        }
        self.assertRedirects(self.client.post(reverse("patient_create"), data), reverse("patients_list"))
        patient = Patient.objects.get()
        self.assertContains(self.client.get(reverse("patient_detail", args=[patient.pk])), "12345678")
        self.assertRedirects(self.client.post(reverse("patient_update", args=[patient.pk]), {
            **data, "national_id": "87654321", "phone": "22123457",
        }), reverse("patients_list"))
        patient.refresh_from_db()
        self.assertEqual((patient.national_id, patient.phone), ("12345678", "22123457"))
        self.assertRedirects(self.client.post(reverse("patient_delete", args=[patient.pk])), reverse("patients_list"))
        self.assertFalse(Patient.objects.exists())

    def test_specialty_crud_and_admin_account(self):
        self.assertRedirects(self.client.post(reverse("specialty_create"), {"name": "Cardiologie"}), reverse("specialties_list"))
        specialty = Specialty.objects.get()
        self.assertContains(self.client.get(reverse("specialty_detail", args=[specialty.pk])), "Cardiologie")
        self.assertRedirects(self.client.post(reverse("specialty_update", args=[specialty.pk]), {
            "name": "Dermatologie",
        }), reverse("specialties_list"))
        specialty.refresh_from_db()
        self.assertEqual(specialty.name, "Dermatologie")
        self.assertRedirects(self.client.post(reverse("specialty_delete", args=[specialty.pk])), reverse("specialties_list"))
        self.assertFalse(Specialty.objects.exists())

        user_create = reverse("admin:AccountApp_user_add")
        password = "AppTest$MotDePasse19"
        response = self.client.post(user_create, {
            "username": "bureau", "first_name": "Mohamed", "last_name": "Jamazi",
            "password1": password, "password2": password, "usable_password": "true", "_save": "Enregistrer",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.get(username="bureau").check_password(password))
