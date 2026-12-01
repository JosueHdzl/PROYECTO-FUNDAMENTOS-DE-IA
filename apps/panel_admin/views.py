import json
import logging
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from ai_engine.loader import get_ai_loader
from ai_engine.pipeline import generar_qr_y_hash_aspirante
from apps.aspirantes.models import (
    Aspirante,
    AuditoriaDictamen,
    DocumentoExpediente,
    ValidacionBiometrica,
)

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


@login_required
@require_GET
def dashboard_ia_red_neuronal_view(request: HttpRequest) -> HttpResponse:
    """
    Dashboard Ejecutivo de Arquitectura de Red Neuronal Local y Telemetria Estadistica.
    Visualiza el flujo completo de procesamiento de datos en el motor local (OpenCV, RF+ELA,
    EasyOCR+TF-IDF/LR, RetinaFace+ArcFace) junto con estadisticas reales de inferencia.
    """
    if not request.user.is_staff:
        return redirect("aspirantes:bienvenida")

    loader = get_ai_loader()
    loader.cargar_modelos_joblib()

    total_expedientes = Aspirante.objects.count()
    total_documentos = DocumentoExpediente.objects.count()
    total_biometrias = ValidacionBiometrica.objects.count()

    agg_asp = Aspirante.objects.aggregate(avg_integridad=Avg("puntaje_integridad"))
    agg_doc = DocumentoExpediente.objects.aggregate(
        avg_calidad=Avg("puntaje_calidad"),
        avg_confianza=Avg("confianza_ia"),
        avg_ela=Avg("anomalia_ela"),
    )
    agg_bio = ValidacionBiometrica.objects.aggregate(
        avg_similitud=Avg("similitud_porcentaje"),
        avg_distancia=Avg("distancia_coseno"),
    )

    docs_validos_count = DocumentoExpediente.objects.filter(estatus_validacion="VALIDO").count()
    tasa_validacion_doc = (
        round((docs_validos_count / total_documentos) * 100.0, 1)
        if total_documentos > 0
        else 0.0
    )

    aprobados_auto = Aspirante.objects.filter(estatus_general="APROBADO_AUTO").count()
    aprobados_manual = Aspirante.objects.filter(estatus_general="APROBADO_MANUAL").count()
    revision_manual = Aspirante.objects.filter(estatus_general="REVISION_MANUAL").count()
    rechazados = Aspirante.objects.filter(estatus_general="RECHAZADO").count()
    en_proceso = Aspirante.objects.filter(estatus_general="EN_PROCESO").count()

    # Desglose por tipo documental para grafica corporativa
    tipos_orden = [
        ("INE_ANVERSO", "INE Anverso"),
        ("INE_REVERSO", "INE Reverso"),
        ("ACTA_NACIMIENTO", "Acta Nacimiento"),
        ("CURP", "Constancia CURP"),
        ("COMPROBANTE_DOMICILIO", "Comp. Domicilio"),
    ]
    labels_tipos = []
    serie_validos = []
    serie_observados = []
    for codigo_t, etiqueta_t in tipos_orden:
        labels_tipos.append(etiqueta_t)
        v_cnt = DocumentoExpediente.objects.filter(
            tipo_documento=codigo_t, estatus_validacion="VALIDO"
        ).count()
        o_cnt = DocumentoExpediente.objects.filter(tipo_documento=codigo_t).exclude(
            estatus_validacion="VALIDO"
        ).count()
        serie_validos.append(v_cnt)
        serie_observados.append(o_cnt)

    # Promedios de los 4 pilares
    pilares_suma = [0.0, 0.0, 0.0, 0.0]
    aspirantes_con_desglose = Aspirante.objects.exclude(desglose_puntaje_json={})
    cnt_desglose = aspirantes_con_desglose.count()
    if cnt_desglose > 0:
        for asp in aspirantes_con_desglose:
            d = asp.desglose_puntaje_json or {}
            pilares_suma[0] += float(d.get("calidad_visual_forense_20", 0.0))
            pilares_suma[1] += float(d.get("clasificacion_documental_20", 0.0))
            pilares_suma[2] += float(d.get("identidad_ancla_30", 0.0))
            pilares_suma[3] += float(d.get("biometria_facial_30", 0.0))
        pilares_promedio = [round(s / cnt_desglose, 2) for s in pilares_suma]
    else:
        pilares_promedio = [0.0, 0.0, 0.0, 0.0]

    ultimas_inferencias = list(
        DocumentoExpediente.objects.select_related("aspirante")
        .order_by("-actualizado_en")[:10]
    )

    metricas_ia = {}
    ruta_metricas = Path(settings.TRAINING_DIR) / "resultados" / "metricas_resumen.json"
    if ruta_metricas.exists():
        try:
            with open(ruta_metricas, "r", encoding="utf-8") as f:
                metricas_ia = json.load(f)
        except Exception:
            metricas_ia = {}

    chart_payload = {
        "tipos_labels": labels_tipos,
        "tipos_validos": serie_validos,
        "tipos_observados": serie_observados,
        "estatus_labels": [
            "Aprobado Auto",
            "Aprobado Manual",
            "Revision Manual",
            "Rechazado",
            "En Proceso",
        ],
        "estatus_values": [
            aprobados_auto,
            aprobados_manual,
            revision_manual,
            rechazados,
            en_proceso,
        ],
        "pilares_promedio": pilares_promedio,
        "pilares_maximo": [20.0, 20.0, 30.0, 30.0],
    }

    context = {
        "active_section": "red_neuronal",
        "estatus_filtro": "",
        "total_expedientes": total_expedientes,
        "total_documentos": total_documentos,
        "total_biometrias": total_biometrias,
        "promedio_integridad": round(float(agg_asp["avg_integridad"] or 0.0), 1),
        "promedio_calidad": round(float(agg_doc["avg_calidad"] or 0.0), 1),
        "promedio_confianza": round(float(agg_doc["avg_confianza"] or 0.0), 1),
        "promedio_ela": round(float(agg_doc["avg_ela"] or 0.0), 2),
        "promedio_similitud": round(float(agg_bio["avg_similitud"] or 0.0), 1),
        "promedio_distancia": round(float(agg_bio["avg_distancia"] or 0.0), 4),
        "tasa_validacion_doc": tasa_validacion_doc,
        "modelos_joblib_listos": loader.modelos_joblib_listos,
        "easyocr_listo": loader.ocr_reader is not None,
        "metricas_ia": metricas_ia,
        "ultimas_inferencias": ultimas_inferencias,
        "chart_payload_json": json.dumps(chart_payload, ensure_ascii=False),
    }
    return render(request, "panel_admin/red_neuronal.html", context)


def estadisticas_admin_view(request: HttpRequest) -> HttpResponse:
    """
    Vista dedicada exclusivamente a estadisticas detalladas de inscripciones y documentos
    en lenguaje claro para personal administrativo y Servicios Escolares.
    """
    if not request.user.is_staff:
        return redirect("aspirantes:bienvenida")

    total_expedientes = Aspirante.objects.count()
    aprobados_auto = Aspirante.objects.filter(estatus_general="APROBADO_AUTO").count()
    aprobados_manual = Aspirante.objects.filter(estatus_general="APROBADO_MANUAL").count()
    total_aprobados = aprobados_auto + aprobados_manual
    por_revisar = Aspirante.objects.filter(estatus_general="REVISION_MANUAL").count()
    rechazados = Aspirante.objects.filter(estatus_general__in=["RECHAZADO", "RECHAZADO_MANUAL"]).count()
    incompletos = Aspirante.objects.filter(estatus_general="EN_PROCESO").count()

    tasa_aprobacion = (
        round((total_aprobados / total_expedientes) * 100.0, 1)
        if total_expedientes > 0
        else 0.0
    )

    total_documentos = DocumentoExpediente.objects.count()
    docs_validos = DocumentoExpediente.objects.filter(estatus_validacion="VALIDO").count()
    tasa_validacion_doc = (
        round((docs_validos / total_documentos) * 100.0, 1)
        if total_documentos > 0
        else 0.0
    )

    tipos_orden = [
        ("INE_ANVERSO", "INE (Frente)"),
        ("INE_REVERSO", "INE (Reverso)"),
        ("ACTA_NACIMIENTO", "Acta de Nacimiento"),
        ("CURP", "Constancia CURP"),
        ("COMPROBANTE_DOMICILIO", "Comprobante de Domicilio"),
    ]
    desglose_documentos = []
    labels_tipos = []
    serie_validos = []
    serie_observados = []

    for codigo_t, etiqueta_t in tipos_orden:
        total_t = DocumentoExpediente.objects.filter(tipo_documento=codigo_t).count()
        validos_t = DocumentoExpediente.objects.filter(
            tipo_documento=codigo_t, estatus_validacion="VALIDO"
        ).count()
        obs_t = total_t - validos_t
        tasa_t = round((validos_t / total_t) * 100.0, 1) if total_t > 0 else 0.0
        labels_tipos.append(etiqueta_t)
        serie_validos.append(validos_t)
        serie_observados.append(obs_t)
        desglose_documentos.append({
            "etiqueta": etiqueta_t,
            "total": total_t,
            "validos": validos_t,
            "observados": obs_t,
            "tasa": tasa_t,
        })

    total_biometrias = ValidacionBiometrica.objects.count()
    biometrias_ok = ValidacionBiometrica.objects.filter(coincide=True).count()
    agg_bio = ValidacionBiometrica.objects.aggregate(avg_similitud=Avg("similitud_porcentaje"))
    promedio_coincidencia = round(float(agg_bio["avg_similitud"] or 0.0), 1)

    etiquetas_estatus_doc = {
        "VALIDO": ("Válido", "gov-badge-emerald"),
        "DUDOSO": ("Por revisar", "gov-badge-amber"),
        "RECHAZADO_CALIDAD": ("Imagen borrosa", "gov-badge-crimson"),
        "RECHAZADO_TIPO": ("Documento incorrecto", "gov-badge-crimson"),
        "DISCREPANCIA_DATOS": ("Datos no coinciden", "gov-badge-crimson"),
        "PENDIENTE": ("Pendiente", "gov-badge-slate"),
    }
    etiquetas_nombre_doc = dict(tipos_orden)

    actividad_reciente = []
    for doc in DocumentoExpediente.objects.select_related("aspirante").order_by("-actualizado_en")[:10]:
        est_texto, est_clase = etiquetas_estatus_doc.get(
            doc.estatus_validacion, (doc.estatus_validacion, "gov-badge-slate")
        )
        actividad_reciente.append({
            "folio": doc.aspirante.folio,
            "nombre": doc.aspirante.nombre_completo or doc.aspirante.user.username,
            "documento": etiquetas_nombre_doc.get(doc.tipo_documento, doc.tipo_documento),
            "estatus_texto": est_texto,
            "estatus_clase": est_clase,
            "fecha": doc.actualizado_en,
        })

    chart_payload = {
        "estatus_labels": ["Aprobados", "Por Revisar", "Rechazados", "Incompletos"],
        "estatus_values": [total_aprobados, por_revisar, rechazados, incompletos],
        "tipos_labels": labels_tipos,
        "tipos_validos": serie_validos,
        "tipos_observados": serie_observados,
    }

    context = {
        "active_section": "estadisticas",
        "estatus_filtro": "",
        "total_expedientes": total_expedientes,
        "total_aprobados": total_aprobados,
        "tasa_aprobacion": tasa_aprobacion,
        "por_revisar": por_revisar,
        "rechazados": rechazados,
        "incompletos": incompletos,
        "total_documentos": total_documentos,
        "docs_validos": docs_validos,
        "tasa_validacion_doc": tasa_validacion_doc,
        "total_biometrias": total_biometrias,
        "biometrias_ok": biometrias_ok,
        "promedio_coincidencia": promedio_coincidencia,
        "desglose_documentos": desglose_documentos,
        "actividad_reciente": actividad_reciente,
        "chart_payload_json": json.dumps(chart_payload, ensure_ascii=False),
    }
    return render(request, "panel_admin/estadisticas.html", context)
