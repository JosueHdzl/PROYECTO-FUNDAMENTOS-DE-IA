from django.urls import path
from apps.aspirantes import views

app_name = "aspirantes"

urlpatterns = [
    path("", views.bienvenida_view, name="bienvenida"),
    path("privacidad/", views.privacidad_view, name="privacidad"),
    path("registro/", views.registro_cuenta_view, name="registro_cuenta"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("expediente/", views.flujo_kyc_view, name="flujo_kyc"),
    path("mi-expediente/", views.dashboard_aspirante_view, name="dashboard_aspirante"),
    path("verificar-pase/<str:folio>/", views.verificar_pase_view, name="verificar_pase"),
    # API endpoints AJAX / Fetch
    path("api/documentos/analizar/", views.api_analizar_documento, name="api_analizar_documento"),
    path("api/identidad/confirmar/", views.api_actualizar_identidad_ancla, name="api_confirmar_identidad"),
    path("api/biometria/verificar/", views.api_verificar_biometria, name="api_verificar_biometria"),
]
