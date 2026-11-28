import logging
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFont

from ai_engine.ocr_classifier import normalizar_texto_nlp

logger = logging.getLogger(__name__)

COLOR_ESMERALDA_HEX = "#059669"
COLOR_CARMESI_HEX = "#DC2626"
COLOR_INDIGO_HEX = "#1E3A8A"

PALABRAS_CLAVE_ENTIDAD = [
    "INSTITUTO NACIONAL ELECTORAL",
    "CREDENCIAL PARA VOTAR",
    "NOMBRE",
    "DOMICILIO",
    "CURP",
    "CLAVE DE ELECTOR",
    "VIGENCIA",
    "FECHA DE NACIMIENTO",
    "ACTA DE NACIMIENTO",
    "REGISTRO CIVIL",
    "RENAPO",
    "CLAVE UNICA",
    "COMISION FEDERAL DE ELECTRICIDAD",
    "CFE",
    "AGUA Y DRENAJE",
    "TELMEX",
    "TOTAL A PAGAR",
    "IDMEX",
]


def generar_imagen_auditada_xai(
    ruta_imagen_base: str,
    ruta_salida_xai: str,
    detecciones_ocr: List[Dict],
    calidad_info: Dict,
    validacion_cruzada: Dict,
) -> str:
    """
    Sobre una copia de la imagen enderezada, dibuja con Pillow (ImageDraw):
    - Recuadros verde esmeralda (#059669) con etiqueta discreta en los bounding boxes
      donde OCR identifico entidades validas (CURP, nombre, vigencia, encabezado oficial)
      o lecturas con confianza >= 0.45.
    - Recuadros rojo carmesi (#DC2626) donde la confianza OCR sea < 0.45 o existan
      discrepancias de datos / baja calidad.
    """
    Path(ruta_salida_xai).parent.mkdir(parents=True, exist_ok=True)

    with Image.open(ruta_imagen_base) as img_in:
        img_xai = img_in.convert("RGB")
        draw = ImageDraw.Draw(img_xai)
        ancho, alto = img_xai.size

        try:
            fuente = ImageFont.load_default()
        except Exception:
            fuente = None

        grosor_trazo = max(2, int(min(ancho, alto) / 320))

        for det in detecciones_ocr:
            bbox = det.get("bbox", [])
            texto = str(det.get("texto", "")).strip()
            conf = float(det.get("confianza", 0.0))

            if len(bbox) < 4:
                continue

            xs = [int(pt[0]) for pt in bbox]
            ys = [int(pt[1]) for pt in bbox]
            x1, y1, x2, y2 = max(0, min(xs)), max(0, min(ys)), min(ancho - 1, max(xs)), min(alto - 1, max(ys))
            if x2 <= x1 or y2 <= y1:
                continue

            txt_norm = normalizar_texto_nlp(texto)
            es_entidad_clave = any(kw in txt_norm for kw in PALABRAS_CLAVE_ENTIDAD) or len(txt_norm) == 18

            if conf < 0.45:
                color = COLOR_CARMESI_HEX
                etiqueta = f"LOW-OCR {int(conf * 100)}%"
            elif es_entidad_clave:
                color = COLOR_ESMERALDA_HEX
                etiqueta = f"ENTITY {int(conf * 100)}%"
            else:
                color = COLOR_ESMERALDA_HEX
                etiqueta = f"OCR {int(conf * 100)}%"

            draw.rectangle([x1, y1, x2, y2], outline=color, width=grosor_trazo)

            # Dibujar pastilla superior de telemetria en entidades clave o cajas con baja confianza
            if es_entidad_clave or conf < 0.45:
                alto_tag = 16
                ancho_tag = min(ancho - x1, max(68, len(etiqueta) * 7))
                y_tag_top = max(0, y1 - alto_tag)
                draw.rectangle(
                    [x1, y_tag_top, x1 + ancho_tag, y_tag_top + alto_tag],
                    fill=color,
                )
                draw.text((x1 + 4, y_tag_top + 2), etiqueta, fill="#FFFFFF", font=fuente)

        # Si no hubo detecciones OCR (ej. PDF nativo sin cajas o imagen muy degradada),
        # dibujar marco perimetral de auditoria forense
        es_valido_global = bool(
            calidad_info.get("aprobada", True) and validacion_cruzada.get("coincide", True)
        )
        color_marco = COLOR_ESMERALDA_HEX if es_valido_global else COLOR_CARMESI_HEX
        draw.rectangle(
            [4, 4, ancho - 5, alto - 5],
            outline=color_marco,
            width=max(3, grosor_trazo + 1),
        )

        # Banda superior de sello de auditoria XAI
        sello_texto = (
            f"UTSC XAI AUDIT | CALIDAD: {calidad_info.get('puntaje', 0)}% | "
            f"ELA: {calidad_info.get('ela_anomalia', 0)} | "
            f"ESTATUS: {'VERIFICADO' if es_valido_global else 'OBSERVACION FORENSE'}"
        )
        draw.rectangle([4, 4, min(ancho - 5, 480), 26], fill=color_marco)
        draw.text((12, 8), sello_texto, fill="#FFFFFF", font=fuente)

        img_xai.save(str(ruta_salida_xai), format="JPEG", quality=93)

    return str(ruta_salida_xai)
