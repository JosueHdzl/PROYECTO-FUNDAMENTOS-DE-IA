import json
import logging
from datetime import datetime, timezone

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from ai_engine.pipeline import (
    calcular_puntaje_expediente_y_semaforo,
    procesar_biometria_pipeline,
    procesar_documento_pipeline,
)
from apps.aspirantes.forms import LoginAspiranteForm, RegistroAspiranteForm
from apps.aspirantes.models import (
    Aspirante,
    AuditoriaDictamen,
    DocumentoExpediente,
    ValidacionBiometrica,
)

logger = logging.getLogger(__name__)

TIPOS_PERMITIDOS_SUBIDA = {
    "INE_ANVERSO",
    "INE_REVERSO",
    "ACTA_NACIMIENTO",
    "CURP",
    "COMPROBANTE_DOMICILIO",
}

EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
MAX_TAMANO_ARCHIVO = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 15 * 1024 * 1024)


def _obtener_o_crear_aspirante(user: User, request: HttpRequest) -> Aspirante:
    aspirante, creado = Aspirante.objects.get_or_create(user=user)
    if creado or not aspirante.acepto_privacidad:
        if request.session.get("acepto_privacidad_utsc", False):
            aspirante.acepto_privacidad = True
            fecha_iso = request.session.get("fecha_privacidad_utsc")
            if fecha_iso:
                try:
                    aspirante.fecha_aceptacion_privacidad = datetime.fromisoformat(fecha_iso)
                except Exception:
                    aspirante.fecha_aceptacion_privacidad = datetime.now(timezone.utc)
            else:
                aspirante.fecha_aceptacion_privacidad = datetime.now(timezone.utc)
            if aspirante.paso_actual < 3:
                aspirante.paso_actual = 3
            aspirante.save()
    return aspirante


@require_GET
def bienvenida_view(request: HttpRequest) -> HttpResponse:
    """
    Pantalla 0: Bienvenida Institucional UTSC.
    """
    return render(request, "aspirantes/bienvenida.html")


@require_http_methods(["GET", "POST"])
def privacidad_view(request: HttpRequest) -> HttpResponse:
    """
    Pantalla 1: Aviso de Privacidad y Documento de Seguridad con consentimiento obligatorio de ambos documentos.
    """
    context_urls = {
        "url_aviso_imagen": getattr(
            settings,
            "URL_AVISO_PRIVACIDAD",
            "https://utsc.edu.mx/wp-content/uploads/2025/03/API-Autorizacion-de-Uso-de-Imagen.pdf",
        ),
        "url_documento_seguridad": getattr(
            settings,
            "URL_DOCUMENTO_SEGURIDAD",
            "https://utsc.edu.mx/wp-content/uploads/2025/10/Documento_de_Seguridad-3.pdf",
        ),
    }

    if request.method == "POST":
        acepto_1 = request.POST.get("acepto_aviso_imagen") == "on"
        acepto_2 = request.POST.get("acepto_doc_seguridad") == "on"
        acepto = acepto_1 and acepto_2
        if not acepto:
            messages.error(
                request,
                "Debe aceptar ambos documentos oficiales (Autorizacion de Uso de Imagen y Documento de Seguridad) para continuar.",
            )
            return render(
                request,
                "aspirantes/privacidad.html",
                context_urls,
            )

        ahora_utc = datetime.now(timezone.utc)
        request.session["acepto_privacidad_utsc"] = True
        request.session["fecha_privacidad_utsc"] = ahora_utc.isoformat()

        if request.user.is_authenticated:
            aspirante = _obtener_o_crear_aspirante(request.user, request)
            aspirante.acepto_privacidad = True
            aspirante.fecha_aceptacion_privacidad = ahora_utc
            if aspirante.paso_actual < 3:
                aspirante.paso_actual = 3
            aspirante.save()
            return redirect("aspirantes:flujo_kyc")

        return redirect("aspirantes:registro_cuenta")

    return render(
        request,
        "aspirantes/privacidad.html",
        context_urls,
    )


@require_http_methods(["GET", "POST"])
def registro_cuenta_view(request: HttpRequest) -> HttpResponse:
    """
    Pantalla 2: Creacion de Cuenta del Aspirante con alerta destacada de resguardo de credenciales.
    """
    if request.user.is_authenticated:
        return redirect("aspirantes:flujo_kyc")

    # Exigir paso previo de Aviso de Privacidad
    if not request.session.get("acepto_privacidad_utsc", False):
        return redirect("aspirantes:privacidad")

    if request.method == "POST":
        form = RegistroAspiranteForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            username = form.cleaned_data["username"]
            password = form.cleaned_data["password"]

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
            )
            aspirante = Aspirante.objects.create(
                user=user,
                correo_electronico=email,
                acepto_privacidad=True,
                fecha_aceptacion_privacidad=datetime.now(timezone.utc),
                paso_actual=3,
            )
            login(request, user)
            logger.info("Cuenta creada para aspirante con folio: %s", aspirante.folio)
            return redirect("aspirantes:flujo_kyc")
    else:
        form = RegistroAspiranteForm()

    return render(request, "aspirantes/registro_cuenta.html", {"form": form})


@require_http_methods(["GET", "POST"])
def login_view(request: HttpRequest) -> HttpResponse:
    """
    Acceso para retomar tramite en el paso exacto o resubir documentos rechazados.
    """
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("panel_admin:dashboard")
        aspirante = _obtener_o_crear_aspirante(request.user, request)
        if aspirante.paso_actual >= 6:
            return redirect("aspirantes:dashboard_aspirante")
        return redirect("aspirantes:flujo_kyc")

    if request.method == "POST":
        form = LoginAspiranteForm(request.POST)
        if form.is_valid():
            ident = form.cleaned_data["identificador"].strip()
            pwd = form.cleaned_data["password"]

            user = authenticate(request, username=ident, password=pwd)
            if user is None:
                user_por_email = User.objects.filter(email__iexact=ident).first()
                if user_por_email:
                    user = authenticate(request, username=user_por_email.username, password=pwd)

            if user is not None:
                login(request, user)
                if user.is_staff and not hasattr(user, "aspirante"):
                    return redirect("panel_admin:dashboard")
                aspirante = _obtener_o_crear_aspirante(user, request)
                if aspirante.paso_actual >= 6 or aspirante.estatus_general != "EN_PROCESO":
                    return redirect("aspirantes:dashboard_aspirante")
                return redirect("aspirantes:flujo_kyc")

            messages.error(
                request,
                "Credenciales invalidas. Verifique su usuario o correo electronico y su contrasena.",
            )
    else:
        form = LoginAspiranteForm()

    return render(request, "aspirantes/login.html", {"form": form})


@require_http_methods(["GET", "POST"])
def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect("aspirantes:bienvenida")


@login_required
@require_GET
def flujo_kyc_view(request: HttpRequest) -> HttpResponse:
    """
    Pantallas 3, 4 y 5: Stepper KYC bancario:
    Paso 3: INE Ancla (INE_ANVERSO + INE_REVERSO) + Zero-Typing
    Paso 4: Documentos Secundarios (ACTA_NACIMIENTO, CURP, COMPROBANTE_DOMICILIO)
    Paso 5: Biometria Facial en Vivo (Selfie vs Rostro INE)
    """
    aspirante = _obtener_o_crear_aspirante(request.user, request)
    if not aspirante.acepto_privacidad:
        return redirect("aspirantes:privacidad")

    documentos = {d.tipo_documento: d for d in aspirante.documentos.all()}
    ine_anverso_ok = (
        "INE_ANVERSO" in documentos
        and documentos["INE_ANVERSO"].estatus_validacion not in ("RECHAZADO_CALIDAD", "RECHAZADO_TIPO")
    )
    ine_reverso_ok = (
        "INE_REVERSO" in documentos
        and documentos["INE_REVERSO"].estatus_validacion not in ("RECHAZADO_CALIDAD", "RECHAZADO_TIPO")
    )
    ancla_completa = bool(ine_anverso_ok and ine_reverso_ok)

    secundarios_completos = all(
        t in documentos and documentos[t].estatus_validacion not in ("RECHAZADO_CALIDAD", "RECHAZADO_TIPO")
        for t in ("ACTA_NACIMIENTO", "CURP", "COMPROBANTE_DOMICILIO")
    )

    biometria_obj = getattr(aspirante, "biometria", None)

    # Determinar paso activo inicial del stepper
    paso_stepper = 3
    if ancla_completa:
        paso_stepper = 4
    if ancla_completa and secundarios_completos:
        paso_stepper = 5

    # Serializar estado de documentos existentes para hidratar la interfaz
    docs_estado_json = {}
    for tipo, doc in documentos.items():
        docs_estado_json[tipo] = {
            "id": doc.id,
            "estatus": doc.estatus_validacion,
            "confianza": doc.confianza_ia,
            "calidad": doc.puntaje_calidad,
            "ela": doc.anomalia_ela,
            "intentos": doc.intentos,
            "original_url": doc.archivo_original.url if doc.archivo_original else "",
            "enderezado_url": doc.archivo_enderezado.url if doc.archivo_enderezado else "",
            "xai_url": doc.archivo_auditado_xai.url if doc.archivo_auditado_xai else "",
            "detalle": (doc.diagnostico_json or {}).get("validacion_cruzada", {}).get("detalle", ""),
        }

    context = {
        "aspirante": aspirante,
        "documentos": documentos,
        "ancla_completa": ancla_completa,
        "secundarios_completos": secundarios_completos,
        "biometria": biometria_obj,
        "paso_stepper": paso_stepper,
        "docs_estado_json": json.dumps(docs_estado_json, ensure_ascii=False),
    }
    return render(request, "aspirantes/flujo_kyc.html", context)


@login_required
@require_GET
def dashboard_aspirante_view(request: HttpRequest) -> HttpResponse:
    """
    Pantalla 6: Dictamen Final, Medidor Radial 0-100%, Pase Digital QR o Re-carga individual.
    """
    aspirante = _obtener_o_crear_aspirante(request.user, request)
    desglose = calcular_puntaje_expediente_y_semaforo(aspirante)

    orden_tipos = [
        ("INE_ANVERSO", "Credencial INE (Anverso / Frente)"),
        ("INE_REVERSO", "Credencial INE (Reverso)"),
        ("ACTA_NACIMIENTO", "Acta de Nacimiento Certificada"),
        ("CURP", "Constancia Oficial CURP (RENAPO)"),
        ("COMPROBANTE_DOMICILIO", "Comprobante de Domicilio (Politica Flexible)"),
    ]
    mapa_docs = {d.tipo_documento: d for d in aspirante.documentos.all()}
    tarjetas_documentos = []
    for codigo, etiqueta in orden_tipos:
        doc = mapa_docs.get(codigo)
        tarjetas_documentos.append(
            {
                "codigo": codigo,
                "etiqueta": etiqueta,
                "doc": doc,
                "requiere_recarga": (
                    doc is None
                    or doc.estatus_validacion in ("RECHAZADO_CALIDAD", "RECHAZADO_TIPO", "DISCREPANCIA_DATOS", "DUDOSO")
                ),
            }
        )

    biometria = getattr(aspirante, "biometria", None)
    auditorias = aspirante.auditorias.all()[:5]

    context = {
        "aspirante": aspirante,
        "desglose": desglose,
        "tarjetas_documentos": tarjetas_documentos,
        "biometria": biometria,
        "auditorias": auditorias,
        "pase_aprobado": aspirante.estatus_general in ("APROBADO_AUTO", "APROBADO_MANUAL"),
    }
    return render(request, "aspirantes/dashboard_aspirante.html", context)


@require_GET
def verificar_pase_view(request: HttpRequest, folio: str) -> HttpResponse:
    """
    Vista publica al escanear el codigo QR (/verificar-pase/<folio>/):
    Muestra la autenticidad criptografica del pase oficial UTSC.
    """
    aspirante = get_object_or_404(Aspirante, folio=folio)
    es_autentico = aspirante.estatus_general in ("APROBADO_AUTO", "APROBADO_MANUAL")
    biometria = getattr(aspirante, "biometria", None)

    context = {
        "aspirante": aspirante,
        "es_autentico": es_autentico,
        "biometria": biometria,
        "timestamp_consulta": datetime.now(timezone.utc),
    }
    return render(request, "aspirantes/verificar_pase.html", context)


# ============================================================================
# ENDPOINTS API (FETCH / AJAX)
# ============================================================================


@login_required
@require_POST
def api_analizar_documento(request: HttpRequest) -> JsonResponse:
    """
    POST /api/documentos/analizar/ (multipart/form-data: tipo_documento, archivo)
    Ejecuta scanner -> forensics -> ocr_classifier -> identity_rules -> xai_visualizer.
    """
    aspirante = _obtener_o_crear_aspirante(request.user, request)
    tipo_documento = (request.POST.get("tipo_documento") or "").strip().upper()
    archivo = request.FILES.get("archivo")

    if tipo_documento not in TIPOS_PERMITIDOS_SUBIDA:
        return JsonResponse(
            {
                "ok": False,
                "error": f"Tipo de documento no reconocido: {tipo_documento}.",
            },
            status=400,
        )

    if not archivo:
        return JsonResponse(
            {
                "ok": False,
                "error": "No se recibio ningun archivo para analizar.",
            },
            status=400,
        )

    if archivo.size > MAX_TAMANO_ARCHIVO:
        return JsonResponse(
            {
                "ok": False,
                "error": "El archivo excede el limite maximo permitido de 15 MB.",
            },
            status=400,
        )

    nombre_lower = archivo.name.lower()
    if not any(nombre_lower.endswith(ext) for ext in EXTENSIONES_PERMITIDAS):
        return JsonResponse(
            {
                "ok": False,
                "error": "Formato no soportado. Suba un archivo JPG, PNG o PDF.",
            },
            status=400,
        )

    # Regla de bloqueo KYC: No permite procesar Acta/CURP/Domicilio sin antes haber procesado INE_ANVERSO e INE_REVERSO
    if tipo_documento in ("ACTA_NACIMIENTO", "CURP", "COMPROBANTE_DOMICILIO"):
        tipos_existentes = set(
            aspirante.documentos.exclude(
                estatus_validacion__in=["RECHAZADO_CALIDAD", "RECHAZADO_TIPO"]
            ).values_list("tipo_documento", flat=True)
        )
        if not {"INE_ANVERSO", "INE_REVERSO"}.issubset(tipos_existentes):
            return JsonResponse(
                {
                    "ok": False,
                    "error": "Primero debe capturar y validar el Anverso y Reverso de su credencial INE como documento ancla.",
                },
                status=400,
            )

    doc_existente = DocumentoExpediente.objects.filter(
        aspirante=aspirante,
        tipo_documento=tipo_documento,
    ).first()

    if doc_existente:
        doc_existente.intentos += 1
        doc_existente.archivo_original = archivo
        doc_existente.save()
        documento_obj = doc_existente
    else:
        documento_obj = DocumentoExpediente.objects.create(
            aspirante=aspirante,
            tipo_documento=tipo_documento,
            archivo_original=archivo,
            intentos=1,
        )

    try:
        respuesta = procesar_documento_pipeline(
            aspirante=aspirante,
            documento_obj=documento_obj,
            tipo_documento=tipo_documento,
        )
        return JsonResponse(respuesta, status=200)
    except Exception as exc:
        logger.exception("Error procesando documento en pipeline IA: %s", exc)
        return JsonResponse(
            {
                "ok": False,
                "error": f"Error interno en el motor de vision por computadora: {str(exc)}",
            },
            status=500,
        )


@login_required
@require_POST
def api_actualizar_identidad_ancla(request: HttpRequest) -> JsonResponse:
    """
    POST /api/identidad/confirmar/
    Permite confirmar y guardar todos los datos personales, de contacto,
    emergencia y domicilio del aspirante (incluyendo los extraidos por Zero-Typing).
    """
    aspirante = _obtener_o_crear_aspirante(request.user, request)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        payload = request.POST

    nombre = (payload.get("nombre") or "").strip().upper()
    ap_paterno = (payload.get("apellido_paterno") or "").strip().upper()
    ap_materno = (payload.get("apellido_materno") or "").strip().upper()
    nombre_nuevo = (payload.get("nombre_completo") or "").strip().upper()

    if (ap_paterno or ap_materno or nombre) and not nombre_nuevo:
        nombre_nuevo = " ".join(p for p in [ap_paterno, ap_materno, nombre] if p).strip()
    elif (ap_paterno or ap_materno or nombre):
        nombre_reconstruido = " ".join(p for p in [ap_paterno, ap_materno, nombre] if p).strip()
        if nombre_reconstruido:
            nombre_nuevo = nombre_reconstruido

    curp_nueva = (payload.get("curp") or "").strip().upper()
    fecha_nueva = (payload.get("fecha_nacimiento") or "").strip()
    edad_nueva = (payload.get("edad") or "").strip()
    sexo_nuevo = (payload.get("sexo") or "").strip().upper()
    estado_civil_nuevo = (payload.get("estado_civil") or "").strip().upper()
    discapacidad_nueva = (payload.get("discapacidad") or "").strip().upper()

    correo_1 = (payload.get("correo_electronico") or "").strip().lower()
    correo_2 = (payload.get("correo_electronico_segundo") or "").strip().lower()
    tel_contacto = (payload.get("telefono_contacto") or "").strip()
    tel_emergencias = (payload.get("telefono_emergencias") or "").strip()
    nom_emergencia = (payload.get("nombre_contacto_emergencia") or "").strip().upper()

    calle_num = (payload.get("calle_numero") or "").strip().upper()
    colonia = (payload.get("colonia") or "").strip().upper()
    cp = (payload.get("codigo_postal") or "").strip()
    municipio = (payload.get("municipio") or "").strip().upper()
    domicilio_nuevo = (payload.get("domicilio_ine") or "").strip().upper()

    if not domicilio_nuevo and (calle_num or colonia or cp or municipio):
        partes_d = [p for p in [calle_num, colonia, municipio, f"C.P. {cp}" if cp else ""] if p]
        domicilio_nuevo = ", ".join(partes_d)

    cambios = []
    if nombre:
        aspirante.nombre = nombre
    if ap_paterno:
        aspirante.apellido_paterno = ap_paterno
    if ap_materno:
        aspirante.apellido_materno = ap_materno

    if nombre_nuevo and nombre_nuevo != aspirante.nombre_completo:
        cambios.append(f"Nombre ajustado de '{aspirante.nombre_completo}' a '{nombre_nuevo}'")
        aspirante.nombre_completo = nombre_nuevo

    if curp_nueva and len(curp_nueva) == 18 and curp_nueva != aspirante.curp:
        colision = Aspirante.objects.filter(curp=curp_nueva).exclude(pk=aspirante.pk).exists()
        if not colision:
            cambios.append(f"CURP ajustada de '{aspirante.curp}' a '{curp_nueva}'")
            aspirante.curp = curp_nueva

    if fecha_nueva:
        try:
            fecha_dt = datetime.strptime(fecha_nueva, "%Y-%m-%d").date()
            if fecha_dt != aspirante.fecha_nacimiento:
                cambios.append(f"Fecha nacimiento ajustada a '{fecha_nueva}'")
                aspirante.fecha_nacimiento = fecha_dt
        except Exception:
            pass

    if edad_nueva.isdigit():
        aspirante.edad = int(edad_nueva)

    if sexo_nuevo and sexo_nuevo != aspirante.sexo:
        aspirante.sexo = sexo_nuevo

    if estado_civil_nuevo:
        aspirante.estado_civil = estado_civil_nuevo

    if discapacidad_nueva:
        aspirante.discapacidad = discapacidad_nueva

    if correo_1:
        aspirante.correo_electronico = correo_1
    if correo_2 is not None:
        aspirante.correo_electronico_segundo = correo_2
    if tel_contacto is not None:
        aspirante.telefono_contacto = tel_contacto
    if tel_emergencias is not None:
        aspirante.telefono_emergencias = tel_emergencias
    if nom_emergencia is not None:
        aspirante.nombre_contacto_emergencia = nom_emergencia

    if calle_num:
        aspirante.calle_numero = calle_num
    if colonia:
        aspirante.colonia = colonia
    if cp:
        aspirante.codigo_postal = cp
    if municipio:
        aspirante.municipio = municipio

    if domicilio_nuevo and domicilio_nuevo != aspirante.domicilio_ine:
        aspirante.domicilio_ine = domicilio_nuevo

    aspirante.save()

    if cambios:
        AuditoriaDictamen.objects.create(
            aspirante=aspirante,
            revisor=request.user,
            accion="SOLICITUD_RECARGA",
            observaciones="Ajuste menor OCR confirmado por aspirante en etapa Zero-Typing: " + " | ".join(cambios),
        )

    return JsonResponse(
        {
            "ok": True,
            "mensaje": "Identidad ancla confirmada y resguardada en el expediente.",
            "cambios_auditados": len(cambios),
        }
    )


@login_required
@require_POST
def api_verificar_biometria(request: HttpRequest) -> JsonResponse:
    """
    POST /api/biometria/verificar/ (multipart/form-data: selfie)
    Ejecuta biometrics.py (RetinaFace + ArcFace) y actualiza el puntaje global y estatus del semaforo.
    """
    aspirante = _obtener_o_crear_aspirante(request.user, request)
    selfie_file = request.FILES.get("selfie")

    if not selfie_file:
        return JsonResponse(
            {
                "ok": False,
                "error": "No se recibio la fotografia selfie para la verificacion biometrica.",
            },
            status=400,
        )

    if selfie_file.size > MAX_TAMANO_ARCHIVO:
        return JsonResponse(
            {
                "ok": False,
                "error": "La imagen selfie excede el limite maximo permitido de 15 MB.",
            },
            status=400,
        )

    bio_obj = ValidacionBiometrica.objects.filter(aspirante=aspirante).first()
    if bio_obj:
        bio_obj.foto_selfie = selfie_file
        bio_obj.save()
    else:
        bio_obj = ValidacionBiometrica.objects.create(
            aspirante=aspirante,
            foto_selfie=selfie_file,
        )

    try:
        resultado = procesar_biometria_pipeline(aspirante, bio_obj)
        return JsonResponse(resultado, status=200)
    except Exception as exc:
        logger.exception("Error en verificacion biometrica facial: %s", exc)
        return JsonResponse(
            {
                "ok": False,
                "error": f"Error durante el analisis biometrico ArcFace: {str(exc)}",
            },
            status=500,
        )
