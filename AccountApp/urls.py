from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("bonjour/<str:classe>/", views.bonjour, name="bonjour"),
    path("doctors/", views.doctors_list, name="doctors_list"),
    path("listview/", views.DoctorListView.as_view(), name="doctor_list_view"),
    path("doctor/create/", views.DoctorCreateView.as_view(), name="doctor_create"),
    path("doctors/create/", views.DoctorCreateView.as_view(), name="doctor_create_plural"),
    path("doctor/<int:doctor_id>/", views.doctor_details, name="doctor_details"),
    path("doctor/<int:pk>/modifier/", views.DoctorUpdateView.as_view(), name="doctor_update"),
    path("doctor/<int:pk>/supprimer/", views.DoctorDeleteView.as_view(), name="doctor_delete"),
    path("patients/", views.patients_list, name="patients_list"),
    path("patients/nouveau/", views.PatientCreateView.as_view(), name="patient_create"),
    path("patients/<int:pk>/", views.PatientDetailView.as_view(), name="patient_detail"),
    path("patients/<int:pk>/modifier/", views.PatientUpdateView.as_view(), name="patient_update"),
    path("patients/<int:pk>/supprimer/", views.PatientDeleteView.as_view(), name="patient_delete"),
    path("specialites/", views.SpecialtyListView.as_view(), name="specialties_list"),
    path("specialites/nouvelle/", views.SpecialtyCreateView.as_view(), name="specialty_create"),
    path("specialites/<int:pk>/", views.SpecialtyDetailView.as_view(), name="specialty_detail"),
    path("specialites/<int:pk>/modifier/", views.SpecialtyUpdateView.as_view(), name="specialty_update"),
    path("specialites/<int:pk>/supprimer/", views.SpecialtyDeleteView.as_view(), name="specialty_delete"),
]
