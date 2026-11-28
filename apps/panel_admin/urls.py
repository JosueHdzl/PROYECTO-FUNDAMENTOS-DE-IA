from django.urls import path
from apps.panel_admin import views

app_name = "panel_admin"

urlpatterns = [
    path("", views.dashboard_admin_view, name="dashboard"),
    path("api/dictamen/<int:aspirante_id>/", views.api_dictamen_manual_view, name="api_dictamen_manual"),
]
