import json
import logging
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from ai_engine.pipeline import generar_qr_y_hash_aspirante
from apps.aspirantes.models import Aspirante, AuditoriaDictamen

logger = logging.getLogger(__name__)


@login_required
@require_GET
def dashboard_admin_view(request: HttpRequest) -> HttpResponse:
    """
    Dashboard AdminLTE v4.10.0 refinado para la Mesa Forense de Servicios Escolares UTSC.
    Incluye KPIs animados, filtros por semaforo, busqueda por folio/CURP/nombre
    y payload completo para el Modal de Inspeccion Forense XAI + JSON.
    """
    if not request.user.is_staff:
        return redirect("aspirantes:bienvenida")

    estatus_filtro = (request.GET.get("estatus") or "").strip().upper()
    busqueda = (request.GET.get("q") or "").strip()

    qs_base = Aspirante.objects.select_related("user", "biometria").prefetch_related(
        "documentos", "auditorias"
    )

    # KPIs globales
    kpi_total = qs_base.count()
    kpi_aprobados = qs_base.filter(
        estatus_general__in=["APROBADO_AUTO", "APROBADO_MANUAL"]
    ).count()
    kpi_revision = qs_base.filter(estatus_general="REVISION_MANUAL").count()
    kpi_rechazados = qs_base.filter(estatus_general="RECHAZADO").count()

    qs_filtrado = qs_base
    if estatus_filtro and estatus_filtro != "TODOS":
        if estatus_filtro == "APROBADOS":
            qs_filtrado = qs_filtrado.filter(
                estatus_general__in=["APROBADO_AUTO", "APROBADO_MANUAL"]
            )
        else:
            qs_filtrado = qs_filtrado.filter(estatus_general=estatus_filtro)

    if busqueda:
        qs_filtrado = qs_filtrado.filter(
            Q(folio__icontains=busqueda)
            | Q(curp__icontains=busqueda)
            | Q(nombre_completo__icontains=busqueda)
            | Q(user__email__icontains=busqueda)
        )

    expedientes = list(qs_filtrado[:150])

    # Construir diccionario JSON indexado por ID de aspirante para el modal forense
    expedientes_forense_map = {}
    orden_tipos = [
        "INE_ANVERSO",
        "INE_REVERSO",
        "ACTA_NACIMIENTO",
        "CURP",
        "COMPROBANTE_DOMICILIO",
    ]
    for asp in expedientes:
        docs_map = {d.tipo_documento: d for d in asp.documentos.all()}
        lista_docs = []
        for t_cod in orden_tipos:
            d_obj = docs_map.get(t_cod)
            if d_obj:
                lista_docs.append(
                    {
                        "tipo": t_cod,
                        "cargado": True,
                        "estatus": d_obj.estatus_validacion,
                        "confianza": d_obj.confianza_ia,
                        "calidad": d_obj.puntaje_calidad,
                        "ela": d_obj.anomalia_ela,
                        "intentos": d_obj.intentos,
                        "original_url": d_obj.archivo_original.url if d_obj.archivo_original else "",
                        "enderezado_url": d_obj.archivo_enderezado.url if d_obj.archivo_enderezado else "",
                        "xai_url": d_obj.archivo_auditado_xai.url if d_obj.archivo_auditado_xai else "",
                        "texto_extraido": d_obj.texto_extraido[:600],
                        "diagnostico": d_obj.diagnostico_json or {},
                    }
                )
            else:
                lista_docs.append(
                    {
                        "tipo": t_cod,
                        "cargado": False,
                        "estatus": "PENDIENTE",
                        "confianza": 0.0,
                        "calidad": 0.0,
                        "ela": 0.0,
                        "intentos": 0,
                        "original_url": "",
                        "enderezado_url": "",
                        "xai_url": "",
                        "texto_extraido": "",
                        "diagnostico": {"mensaje": "Documento aun no cargado por el aspirante."},
                    }
                )

        bio = getattr(asp, "biometria", None)
        bio_dict = {
            "completada": bio is not None,
            "coincide": bio.coincide if bio else False,
            "similitud": bio.similitud_porcentaje if bio else 0.0,
            "distancia_coseno": bio.distancia_coseno if bio else 1.0,
            "umbral": bio.umbral_utilizado if bio else 0.68,
            "rostro_ine_url": (
                bio.rostro_ine_recortado.url
                if (bio and bio.rostro_ine_recortado)
                else ""
            ),
            "selfie_url": bio.foto_selfie.url if (bio and bio.foto_selfie) else "",
            "diagnostico": bio.diagnostico_json if bio else {},
        }

        expedientes_forense_map[str(asp.id)] = {
            "id": asp.id,
            "folio": asp.folio,
            "nombre": asp.nombre_completo or asp.user.username,
            "nombre_pila": asp.nombre,
            "apellido_paterno": asp.apellido_paterno,
            "apellido_materno": asp.apellido_materno,
            "email": asp.correo_electronico or asp.user.email,
            "email_segundo": asp.correo_electronico_segundo,
            "telefono_contacto": asp.telefono_contacto,
            "telefono_emergencias": asp.telefono_emergencias,
            "nombre_contacto_emergencia": asp.nombre_contacto_emergencia,
            "curp": asp.curp or "PENDIENTE",
            "fecha_nacimiento": (
                asp.fecha_nacimiento.strftime("%Y-%m-%d")
                if asp.fecha_nacimiento
                else "PENDIENTE"
            ),
            "edad": asp.edad,
            "sexo": asp.sexo or "PENDIENTE",
            "estado_civil": asp.estado_civil,
            "discapacidad": asp.discapacidad,
            "calle_numero": asp.calle_numero,
            "colonia": asp.colonia,
            "codigo_postal": asp.codigo_postal,
            "municipio": asp.municipio,
            "domicilio_ine": asp.domicilio_ine or "No especificado",
            "domicilio_comprobante": asp.domicilio_comprobante or "No especificado",
            "estatus_general": asp.estatus_general,
            "puntaje_integridad": asp.puntaje_integridad,
            "desglose_puntaje": asp.desglose_puntaje_json or {},
            "hash_integridad": asp.hash_integridad,
            "codigo_qr_url": asp.codigo_qr.url if asp.codigo_qr else "",
            "documentos": lista_docs,
            "biometria": bio_dict,
        }

    # Cargar metricas de entrenamiento si existen en training/resultados/metricas_resumen.json
    metricas_ia = None
    ruta_metricas = Path(settings.TRAINING_DIR) / "resultados" / "metricas_resumen.json"
    if ruta_metricas.exists():
        try:
            with open(ruta_metricas, "r", encoding="utf-8") as f:
                metricas_ia = json.load(f)
        except Exception:
            metricas_ia = None

    context = {
        "kpi_total": kpi_total,
        "kpi_aprobados": kpi_aprobados,
        "kpi_revision": kpi_revision,
        "kpi_rechazados": kpi_rechazados,
        "expedientes": expedientes,
        "estatus_filtro": estatus_filtro or "TODOS",
        "busqueda": busqueda,
        "expedientes_forense_json": json.dumps(expedientes_forense_map, ensure_ascii=False),
        "metricas_ia": metricas_ia,
    }
    return render(request, "panel_admin/dashboard.html", context)


@login_required
@require_POST
def api_dictamen_manual_view(request: HttpRequest, aspirante_id: int) -> JsonResponse:
    """
    POST /panel/api/dictamen/<int:aspirante_id>/ (solo staff)
    Recibe JSON {"accion": "APROBADO_MANUAL" | "RECHAZADO_MANUAL", "observaciones": "..."}.
    Registra AuditoriaDictamen, actualiza estatus_general y, si es aprobado manualmente,
    genera inmediatamente el codigo QR oficial si aun no existia.
    """
    if not request.user.is_staff:
        return JsonResponse(
            {"ok": False, "error": "Permisos insuficientes. Requiere cuenta staff de Servicios Escolares."},
            status=403,
        )

    aspirante = get_object_or_404(Aspirante, pk=aspirante_id)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse(
            {"ok": False, "error": "Cuerpo JSON mal formado."},
            status=400,
        )

    accion = (payload.get("accion") or "").strip().upper()
    observaciones = (payload.get("observaciones") or "").strip()

    if accion not in ("APROBADO_MANUAL", "RECHAZADO_MANUAL"):
        return JsonResponse(
            {
                "ok": False,
                "error": "Accion no valida. Debe ser APROBADO_MANUAL o RECHAZADO_MANUAL.",
            },
            status=400,
        )

    AuditoriaDictamen.objects.create(
        aspirante=aspirante,
        revisor=request.user,
        accion=accion,
        observaciones=observaciones or f"Dictamen manual aplicado por {request.user.username}",
    )

    qr_url = None
    if accion == "APROBADO_MANUAL":
        aspirante.estatus_general = "APROBADO_MANUAL"
        aspirante.save()
        qr_url = generar_qr_y_hash_aspirante(aspirante)
        mensaje = f"Expediente {aspirante.folio} aprobado manualmente. Pase Digital QR generado."
    else:
        aspirante.estatus_general = "RECHAZADO"
        aspirante.save()
        mensaje = (
            f"Expediente {aspirante.folio} marcado como RECHAZADO. "
            "El aspirante podra volver a cargar sus documentos al iniciar sesion."
        )

    return JsonResponse(
        {
            "ok": True,
            "aspirante_id": aspirante.id,
            "folio": aspirante.folio,
            "estatus_general": aspirante.estatus_general,
            "codigo_qr_url": qr_url or (aspirante.codigo_qr.url if aspirante.codigo_qr else None),
            "hash_integridad": aspirante.hash_integridad,
            "mensaje": mensaje,
        }
    )
