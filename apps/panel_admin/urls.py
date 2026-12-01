from django.urls import path
from apps.panel_admin import views

app_name = "panel_admin"

urlpatterns = [
    path("", views.dashboard_admin_view, name="dashboard"),
    path("estadisticas/", views.estadisticas_admin_view, name="estadisticas"),
    path("red-neuronal/", views.dashboard_ia_red_neuronal_view, name="red_neuronal"),
    path("api/dictamen/<int:aspirante_id>/", views.api_dictamen_manual_view, name="api_dictamen_manual"),
]
