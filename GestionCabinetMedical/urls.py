
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from AppointmentApp.api_views import (
    AppointmentViewSet,
    DoctorViewSet,
    PatientViewSet,
    SpecialtyViewSet,
)
from AppointmentApp.views import prescription, welcome

router = DefaultRouter()
router.register("appointments", AppointmentViewSet, basename="appointment")
router.register("doctors", DoctorViewSet, basename="doctor")
router.register("patients", PatientViewSet, basename="patient")
router.register("specialties", SpecialtyViewSet, basename="specialty")

urlpatterns = [
    path('', welcome, name='home'),
    path('accounts/', include('AccountApp.urls')),
    path('rdv/', include('AppointmentApp.urls')),
    path('appointment/', welcome, name='appointment_home'),
    path('appointment/', include(('AppointmentApp.urls', 'legacy_appointment'))),
    path('admin/', admin.site.urls),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
    path('media/prescriptions/<str:filename>', prescription, name='prescription_download'),
]
