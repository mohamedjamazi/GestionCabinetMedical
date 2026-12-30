from django.urls import path, re_path

from . import patient_views, views

urlpatterns = [
    path("", views.AppointmentListView.as_view(), name="appointments_list"),
    path("mes-rdv/", patient_views.MesRdv.as_view(), name="my_appointments"),
    path("mes-rdv/prendre/", patient_views.PrendreRdv.as_view(), name="my_appointment_create"),
    path("mes-rdv/<int:pk>/", patient_views.DetailRdv.as_view(), name="my_appointment_detail"),
    path("mes-rdv/<int:pk>/modifier/", patient_views.UpdateRdv.as_view(), name="my_appointment_update"),
    path("mes-rdv/<int:pk>/annuler/", patient_views.AnnulerRdv.as_view(), name="my_appointment_cancel"),
    re_path(r"^rendez-vous/(?P<status>en-attente|confirme|annule)/$", views.appointments_by_status, name="appointments_by_status"),
    path("detail/<int:pk>/", views.AppointmentDetailView.as_view(), name="appointment_detail"),
    path("detail/<int:pk>/ordonnance/", views.prescription, name="appointment_prescription"),
    path("<int:patient_id>/", views.mes_rdv, name="mes_rdv"),
    path("<int:patient_id>/nouveau/", views.PrendreRdv.as_view(), name="appointment_create"),
    path("<int:patient_id>/<int:rdv_id>/", views.detail_rdv, name="detail_rdv"),
    path("<int:patient_id>/<int:pk>/modifier/", views.UpdateRdv.as_view(), name="appointment_update"),
    path("<int:patient_id>/<int:pk>/annuler/", views.cancel_rdv, name="appointment_cancel"),
    path("<int:patient_id>/<int:pk>/supprimer/", views.DeleteRdv.as_view(), name="appointment_delete"),
]
