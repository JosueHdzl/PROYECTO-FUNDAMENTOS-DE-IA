from django.contrib import admin
from apps.aspirantes.models import (
    Aspirante,
    AuditoriaDictamen,
    DocumentoExpediente,
    ValidacionBiometrica,
)


@admin.register(Aspirante)
class AspiranteAdmin(admin.ModelAdmin):
    list_display = ("folio", "nombre_completo", "curp", "estatus_general", "puntaje_integridad", "paso_actual", "actualizado_en")
    search_fields = ("folio", "nombre_completo", "curp", "user__username", "user__email")
    list_filter = ("estatus_general", "acepto_privacidad")


@admin.register(DocumentoExpediente)
class DocumentoExpedienteAdmin(admin.ModelAdmin):
    list_display = ("aspirante", "tipo_documento", "estatus_validacion", "confianza_ia", "puntaje_calidad", "anomalia_ela", "intentos")
    list_filter = ("tipo_documento", "estatus_validacion")


@admin.register(ValidacionBiometrica)
class ValidacionBiometricaAdmin(admin.ModelAdmin):
    list_display = ("aspirante", "similitud_porcentaje", "distancia_coseno", "coincide", "actualizado_en")


@admin.register(AuditoriaDictamen)
class AuditoriaDictamenAdmin(admin.ModelAdmin):
    list_display = ("aspirante", "revisor", "accion", "fecha")
    list_filter = ("accion",)
