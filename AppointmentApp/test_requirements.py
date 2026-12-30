"""Tests des exigences III.2 à IV.16 de l'étude de cas, par requêtes HTTP réelles."""
import tempfile
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Permission
from django.core.files.base import ContentFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from AccountApp.models import Doctor, Patient, Specialty, User

from .models import Appointment

PASSWORD = "Cabinet$Test2026"
Status = Appointment.Status


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_user = User.objects.create_superuser("admin", password=PASSWORD)
        cls.cardio = Specialty.objects.create(name="Cardiologie")
        cls.derma = Specialty.objects.create(name="Dermatologie")
        cls.doctor = Doctor.objects.create_user("doc", password=PASSWORD, last_name="Alpha", license_number="123456", phone="22123456")
        cls.doctor2 = Doctor.objects.create_user("doc2", password=PASSWORD, last_name="Beta", license_number="123457", phone="22123456")
        cls.doctor.specialties.add(cls.cardio)
        cls.doctor2.specialties.add(cls.derma)
        cls.patient = Patient.objects.create_user("maya", password=PASSWORD, national_id="12345678", phone="22123457", birth_date=date(2000, 1, 1))
        cls.other = Patient.objects.create_user("other", password=PASSWORD, national_id="12345679", phone="22123458", birth_date=date(2000, 1, 1))

    def rdv(self, days=2, **kwargs):
        when = (timezone.now() + timedelta(days=days)).replace(second=0, microsecond=0)
        return Appointment.objects.create(**{
            "doctor": self.doctor, "patient": self.patient, "appointment_date": when, "reason": "Motif", **kwargs,
        })

    @staticmethod
    def local_input(when):
        return timezone.localtime(when).strftime("%Y-%m-%dT%H:%M")


class BackOfficeTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.admin_user)

    def test_iii2_patient_admin(self):
        model_admin = admin.site._registry[Patient]
        self.assertIsInstance(model_admin, UserAdmin)
        self.assertTrue(issubclass(model_admin.inlines[0], admin.TabularInline))
        response = self.client.post(reverse("admin:AccountApp_patient_add"), {
            "username": "nouveau", "first_name": "N", "last_name": "P", "email": "n@example.com",
            "national_id": "11112222", "phone": "22123459", "birth_date": "1999-05-04",
            "password1": PASSWORD, "password2": PASSWORD,
            "appointments-TOTAL_FORMS": 0, "appointments-INITIAL_FORMS": 0,
        })
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context["errors"])
        created = Patient.objects.get(username="nouveau")
        self.assertNotEqual(created.password, PASSWORD)
        self.assertTrue(created.check_password(PASSWORD))
        self.rdv(reason="Historique visible")
        page = self.client.get(reverse("admin:AccountApp_patient_change", args=[self.patient.pk]))
        self.assertContains(page, "Historique visible")
        self.assertNotContains(page, 'name="national_id"')
        self.assertContains(self.client.get(reverse("admin:AccountApp_patient_changelist"), {"q": "11112222"}), "11112222")

    def test_iii3_doctor_admin(self):
        self.assertIsInstance(admin.site._registry[Doctor], UserAdmin)
        response = self.client.post(reverse("admin:AccountApp_doctor_add"), {
            "username": "doc3", "license_number": "ABC123", "phone": "22123459", "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertEqual(response.status_code, 302)
        doctor = Doctor.objects.get(username="doc3")
        self.assertTrue(doctor.check_password(PASSWORD))
        page = self.client.get(reverse("admin:AccountApp_doctor_change", args=[doctor.pk]))
        self.assertNotContains(page, 'name="license_number"')
        self.assertContains(page, 'name="specialties"')

    def test_staff_without_superuser_cannot_grant_privileges(self):
        staff = User.objects.create_user("staff", password=PASSWORD, is_staff=True)
        staff.user_permissions.set(Permission.objects.filter(codename__in=("view_patient", "change_patient")))
        self.client.force_login(staff)
        page = self.client.get(reverse("admin:AccountApp_patient_change", args=[self.patient.pk]))
        self.assertContains(page, 'name="phone"')
        for field in ("is_superuser", "is_staff", "groups", "user_permissions"):
            self.assertNotContains(page, f'name="{field}"')

    def test_iii4_appointment_admin(self):
        now = timezone.now()
        self.rdv(appointment_date=now, status=Status.CONFIRMED, duration_minutes=45)
        self.rdv(appointment_date=now + timedelta(microseconds=1), status=Status.CONFIRMED, duration_minutes=32)
        self.rdv(appointment_date=now + timedelta(microseconds=2), duration_minutes=500)
        pending = self.rdv(days=30, status=Status.PENDING)
        self.rdv(days=1, status=Status.CONFIRMED, duration_minutes=900)
        url = reverse("admin:AppointmentApp_appointment_changelist")
        page = self.client.get(url)
        self.assertContains(page, '<td class="field-doctor_confirmed_minutes_today">77</td>', html=True)
        self.assertEqual(admin.site._registry[Appointment].list_per_page, 20)
        counts = {p: self.client.get(url, {"periode": p}).context["cl"].result_count for p in ("today", "week", "upcoming")}
        self.assertEqual((counts["today"], counts["upcoming"]), (3, 2))
        self.assertGreaterEqual(counts["week"], 3)
        self.assertEqual(self.client.get(url, {"status__exact": "PENDING"}).context["cl"].result_count, 2)
        for action, expected in (("confirm_appointments", Status.CONFIRMED), ("cancel_appointments", Status.CANCELLED)):
            self.client.post(url, {"action": action, "_selected_action": [pending.pk]})
            pending.refresh_from_db()
            self.assertEqual(pending.status, expected)
        self.assertContains(self.client.get(reverse("admin:AppointmentApp_appointment_add")), "admin-autocomplete")


class AuthenticationTests(BaseTestCase):
    def register(self, **changes):
        return self.client.post(reverse("register"), {
            "username": "sana", "first_name": "Sana", "last_name": "T", "email": "s@example.com", "national_id": "87654321",
            "phone": "22000000", "birth_date": "1990-02-03", "password1": PASSWORD, "password2": PASSWORD, **changes,
        })

    def test_iv12_to_15_register_login_home_logout(self):
        home = reverse("home")
        self.assertContains(self.client.get(home), reverse("login"))
        self.assertContains(self.client.get(home), reverse("register"))
        self.assertRedirects(self.register(is_staff="on", is_superuser="on"), reverse("login"))
        sana = Patient.objects.get(username="sana")
        self.assertFalse(sana.is_staff or sana.is_superuser)
        response = self.client.post(reverse("login"), {"username": "sana", "password": PASSWORD}, follow=True)
        self.assertRedirects(response, home)
        self.assertContains(response, "Hello, sana")
        self.assertNotContains(response, reverse("register"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertContains(self.client.post(reverse("logout"), follow=True), "Register")

    def test_iv12_register_validates(self):
        for changes in ({"national_id": "123"}, {"national_id": self.patient.national_id}, {"phone": "abc"},
                        {"birth_date": timezone.localdate().isoformat()}, {"username": "doc"}, {"password2": "x"}):
            with self.subTest(changes):
                self.assertEqual(self.register(**changes).status_code, 200)
        self.assertFalse(User.objects.filter(username="sana").exists())

    def test_iv16_access(self):
        for name in ("my_appointments", "my_appointment_create"):
            url = reverse(name)
            self.client.logout()
            self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
            for user, code in ((self.doctor, 403), (self.admin_user, 403), (self.patient, 200)):
                self.client.force_login(User.objects.get(pk=user.pk))
                self.assertEqual(self.client.get(url).status_code, code)
        self.client.force_login(User.objects.get(pk=self.doctor.pk))
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)


class PatientSpaceTests(BaseTestCase):
    def setUp(self):
        self.client.login(username="maya", password=PASSWORD)

    def test_iv5_iv6_bonjour_and_doctor_lists(self):
        self.assertEqual(self.client.get(reverse("bonjour", args=["3A9"])).content.decode(), "Bonjour 3A9")
        for name in ("doctors_list", "doctor_list_view"):
            self.assertContains(self.client.get(reverse(name)), "Cardiologie")

    def test_iv7_book(self):
        url = reverse("my_appointment_create")
        filtered = self.client.get(url, {"specialty": self.cardio.pk}).context["form"].fields["doctor"].queryset
        self.assertEqual(list(filtered), [self.doctor])
        self.assertEqual(self.client.get(url, {"specialty": "abc"}).status_code, 200)
        when = timezone.now() + timedelta(days=3)
        data = {"doctor": self.doctor.pk, "appointment_date": self.local_input(when), "reason": "Douleur",
                "patient": self.other.pk, "status": "CONFIRMED"}
        self.assertRedirects(self.client.post(url, data), reverse("my_appointments"))
        rdv = Appointment.objects.get()
        self.assertEqual((rdv.patient, rdv.status), (self.patient, Status.PENDING))
        self.assertContains(self.client.post(url, data), "déjà un rendez-vous")
        past = {**data, "appointment_date": self.local_input(timezone.now() - timedelta(days=1))}
        self.assertContains(self.client.post(url, past), "dans le futur")
        self.assertEqual(Appointment.objects.count(), 1)

    def test_booking_uses_tunis_time(self):
        tunis_now = timezone.now().astimezone(ZoneInfo("Africa/Tunis"))
        url = reverse("my_appointment_create")
        for minutes, count in ((-30, 0), (30, 1)):
            typed = (tunis_now + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M")
            self.client.post(url, {"doctor": self.doctor.pk, "appointment_date": typed, "reason": "Heure locale"})
            self.assertEqual(Appointment.objects.count(), count)
        self.assertContains(self.client.get(reverse("my_appointments")), (tunis_now + timedelta(minutes=30)).strftime("%d/%m/%Y %H:%M"))

    def test_iv8_iv9_list_and_detail_are_private_and_sorted(self):
        late, early = self.rdv(days=5), self.rdv(days=2)
        foreign = self.rdv(days=3, patient=self.other)
        self.assertEqual(list(self.client.get(reverse("my_appointments")).context["appointments"]), [early, late])
        page = self.client.get(reverse("my_appointment_detail", args=[early.pk]))
        self.assertContains(page, reverse("my_appointments"))
        self.assertNotContains(page, reverse("mes_rdv", args=[self.patient.pk]))
        for name in ("my_appointment_detail", "my_appointment_update"):
            self.assertEqual(self.client.get(reverse(name, args=[foreign.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("my_appointment_cancel", args=[foreign.pk])).status_code, 404)
        foreign.refresh_from_db()
        self.assertEqual(foreign.status, Status.PENDING)

    def test_iv10_update_only_while_pending(self):
        rdv, taken = self.rdv(), self.rdv(days=4, patient=self.other)
        url = reverse("my_appointment_update", args=[rdv.pk])
        self.assertContains(self.client.get(reverse("my_appointments")), url)
        self.assertEqual(list(self.client.get(url).context["form"].fields), ["appointment_date", "reason"])
        clash = {"appointment_date": self.local_input(taken.appointment_date), "reason": "X"}
        self.assertContains(self.client.post(url, clash), "déjà un rendez-vous")
        data = {"appointment_date": self.local_input(timezone.now() + timedelta(days=9)), "reason": "Nouveau", "status": "CONFIRMED"}
        self.assertRedirects(self.client.post(url, data), reverse("my_appointments"))
        rdv.refresh_from_db()
        self.assertEqual((rdv.reason, rdv.status), ("Nouveau", Status.PENDING))
        for status in (Status.CONFIRMED, Status.CANCELLED):
            Appointment.objects.filter(pk=rdv.pk).update(status=status)
            self.assertEqual(self.client.post(url, data).status_code, 404)
            self.assertNotContains(self.client.get(reverse("my_appointments")), url)

    def test_iv11_cancel(self):
        rdv = self.rdv()
        url, page = reverse("my_appointment_cancel", args=[rdv.pk]), reverse("my_appointments")
        self.assertNotContains(self.client.get(page), "disabled>Annuler")
        self.assertEqual(self.client.get(url).status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        strict.login(username="maya", password=PASSWORD)
        self.assertEqual(strict.post(url).status_code, 403)
        self.assertRedirects(self.client.post(url), page)
        rdv.refresh_from_db()
        self.assertEqual(rdv.status, Status.CANCELLED)
        self.assertContains(self.client.get(page), "disabled>Annuler")

    def test_prescription_access(self):
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            rdv = self.rdv()
            rdv.prescription.save("ord.pdf", ContentFile(b"%PDF-1.4"))
            urls = (reverse("appointment_prescription", args=[rdv.pk]), rdv.prescription.url)
            for user, code in ((self.patient, 200), (self.doctor, 200), (self.admin_user, 200), (self.other, 403), (self.doctor2, 403)):
                self.client.force_login(User.objects.get(pk=user.pk))
                for url in urls:
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, code)
                    response.close()
            self.client.logout()
            self.assertEqual(self.client.get(urls[0]).status_code, 302)


class JwtTests(BaseTestCase):
    def token(self, username):
        response = self.client.post(reverse("token_obtain_pair"), {"username": username, "password": PASSWORD})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_jwt(self):
        url = reverse("appointment-list")
        self.assertEqual(self.client.post(reverse("token_obtain_pair"), {"username": "admin", "password": "no"}).status_code, 401)
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.get(url, headers={"Authorization": "Bearer invalide"}).status_code, 401)
        tokens = self.token("admin")
        self.assertEqual(self.client.get(url, headers={"Authorization": f"Bearer {tokens['access']}"}).status_code, 200)
        self.assertIn("access", self.client.post(reverse("token_refresh"), {"refresh": tokens["refresh"]}).json())
        # Un patient obtient un jeton, mais l'API reste soumise aux permissions Django.
        patient = self.token("maya")
        self.assertEqual(self.client.get(url, headers={"Authorization": f"Bearer {patient['access']}"}).status_code, 403)
