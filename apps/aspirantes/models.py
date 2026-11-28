import hashlib
import secrets
import string
from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.db import models


def generar_folio_utsc() -> str:
    caracteres = string.ascii_uppercase + string.digits
    sufijo = "".join(secrets.choice(caracteres) for _ in range(6))
    return f"UTSC-2026-{sufijo}"


class Aspirante(models.Model):
    ESTATUS_CHOICES = [
        ("EN_PROCESO", "En Proceso de Captura"),
        ("APROBADO_AUTO", "Aprobado Automaticamente por IA"),
        ("REVISION_MANUAL", "En Revision Manual por Servicios Escolares"),
        ("RECHAZADO", "Rechazado - Requiere Recaptura"),
        ("APROBADO_MANUAL", "Aprobado Manualmente por Mesa Forense"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="aspirante",
    )
    folio = models.CharField(
        max_length=24,
        unique=True,
        default=generar_folio_utsc,
    )
    hash_integridad = models.CharField(
        max_length=64,
        blank=True,
    )
    acepto_privacidad = models.BooleanField(default=False)
    fecha_aceptacion_privacidad = models.DateTimeField(null=True, blank=True)
    curp = models.CharField(
        max_length=18,
        unique=True,
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=100, blank=True)
    apellido_paterno = models.CharField(max_length=100, blank=True)
    apellido_materno = models.CharField(max_length=100, blank=True)
    nombre_completo = models.CharField(max_length=200, blank=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    edad = models.PositiveSmallIntegerField(null=True, blank=True)
    sexo = models.CharField(max_length=20, blank=True)
    estado_civil = models.CharField(max_length=40, blank=True, default="SOLTERO(A)")
    discapacidad = models.CharField(max_length=150, blank=True, default="NINGUNA")
    correo_electronico = models.EmailField(max_length=150, blank=True)
    correo_electronico_segundo = models.EmailField(max_length=150, blank=True)
    telefono_contacto = models.CharField(max_length=25, blank=True)
    telefono_emergencias = models.CharField(max_length=25, blank=True)
    nombre_contacto_emergencia = models.CharField(max_length=180, blank=True)
    calle_numero = models.CharField(max_length=200, blank=True)
    colonia = models.CharField(max_length=150, blank=True)
    codigo_postal = models.CharField(max_length=12, blank=True)
    municipio = models.CharField(max_length=120, blank=True)
    domicilio_ine = models.TextField(blank=True)
    domicilio_comprobante = models.TextField(blank=True)
    paso_actual = models.PositiveSmallIntegerField(default=1)
    estatus_general = models.CharField(
        max_length=24,
        choices=ESTATUS_CHOICES,
        default="EN_PROCESO",
    )
    puntaje_integridad = models.FloatField(default=0.0)
    desglose_puntaje_json = models.JSONField(default=dict)
    codigo_qr = models.ImageField(
        upload_to="qrs/",
        null=True,
        blank=True,
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aspirante"
        verbose_name_plural = "Aspirantes"
        ordering = ["-actualizado_en"]

    def __str__(self) -> str:
        return f"{self.folio} - {self.nombre_completo or self.user.username}"

    def save(self, *args, **kwargs):
        if not self.folio:
            nuevo = generar_folio_utsc()
            while Aspirante.objects.filter(folio=nuevo).exists():
                nuevo = generar_folio_utsc()
            self.folio = nuevo
        if not self.hash_integridad and self.folio:
            semilla = f"{self.folio}|{self.curp or ''}|{datetime.now(timezone.utc).isoformat()}"
            self.hash_integridad = hashlib.sha256(semilla.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)


class DocumentoExpediente(models.Model):
    TIPO_DOCUMENTO_CHOICES = [
        ("INE_ANVERSO", "Credencial INE (Anverso / Frente)"),
        ("INE_REVERSO", "Credencial INE (Reverso)"),
        ("ACTA_NACIMIENTO", "Acta de Nacimiento Certificada"),
        ("CURP", "Constancia Oficial CURP (RENAPO)"),
        ("COMPROBANTE_DOMICILIO", "Comprobante de Domicilio Reciente"),
    ]

    ESTATUS_VALIDACION_CHOICES = [
        ("VALIDO", "Documento Valido y Verificado"),
        ("RECHAZADO_CALIDAD", "Rechazado por Calidad Visual o Desenfoque"),
        ("RECHAZADO_TIPO", "Rechazado por Tipo Documental Incorrecto"),
        ("DISCREPANCIA_DATOS", "Discrepancia de Identidad contra INE Ancla"),
        ("DUDOSO", "Dudoso - Anomalia Forense para Revision"),
    ]

    aspirante = models.ForeignKey(
        Aspirante,
        on_delete=models.CASCADE,
        related_name="documentos",
    )
    tipo_documento = models.CharField(
        max_length=32,
        choices=TIPO_DOCUMENTO_CHOICES,
    )
    archivo_original = models.FileField(upload_to="originales/")
    archivo_enderezado = models.ImageField(
        upload_to="enderezados/",
        null=True,
        blank=True,
    )
    archivo_auditado_xai = models.ImageField(
        upload_to="auditados_xai/",
        null=True,
        blank=True,
    )
    estatus_validacion = models.CharField(
        max_length=32,
        choices=ESTATUS_VALIDACION_CHOICES,
        default="DUDOSO",
    )
    confianza_ia = models.FloatField(default=0.0)
    puntaje_calidad = models.FloatField(default=0.0)
    anomalia_ela = models.FloatField(default=0.0)
    texto_extraido = models.TextField(blank=True)
    diagnostico_json = models.JSONField(default=dict)
    intentos = models.PositiveSmallIntegerField(default=1)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Documento de Expediente"
        verbose_name_plural = "Documentos de Expediente"
        unique_together = ("aspirante", "tipo_documento")
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.aspirante.folio} - {self.tipo_documento} ({self.estatus_validacion})"


class ValidacionBiometrica(models.Model):
    aspirante = models.OneToOneField(
        Aspirante,
        on_delete=models.CASCADE,
        related_name="biometria",
    )
    foto_selfie = models.ImageField(upload_to="selfies/")
    rostro_ine_recortado = models.ImageField(
        upload_to="rostros/",
        null=True,
        blank=True,
    )
    distancia_coseno = models.FloatField(default=1.0)
    similitud_porcentaje = models.FloatField(default=0.0)
    umbral_utilizado = models.FloatField(default=0.68)
    coincide = models.BooleanField(default=False)
    diagnostico_json = models.JSONField(default=dict)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Validacion Biometrica"
        verbose_name_plural = "Validaciones Biometricas"

    def __str__(self) -> str:
        return f"Biometria {self.aspirante.folio} - {self.similitud_porcentaje}%"


class AuditoriaDictamen(models.Model):
    ACCION_CHOICES = [
        ("APROBADO_MANUAL", "Aprobado Manualmente"),
        ("RECHAZADO_MANUAL", "Rechazado Manualmente"),
        ("SOLICITUD_RECARGA", "Solicitud de Recarga Documental"),
    ]

    aspirante = models.ForeignKey(
        Aspirante,
        on_delete=models.CASCADE,
        related_name="auditorias",
    )
    revisor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
    )
    accion = models.CharField(
        max_length=32,
        choices=ACCION_CHOICES,
    )
    observaciones = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Auditoria de Dictamen"
        verbose_name_plural = "Auditorias de Dictamen"
        ordering = ["-fecha"]

    def __str__(self) -> str:
        return f"{self.aspirante.folio} - {self.accion} ({self.fecha:%Y-%m-%d %H:%M})"
