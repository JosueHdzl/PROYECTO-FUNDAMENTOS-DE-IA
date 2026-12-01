import logging
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)


def _ordenar_puntos_cuadrilatero(pts: np.ndarray) -> np.ndarray:
    """
    Ordena los 4 vertices de un contorno en orden:
    [arriba-izquierda, arriba-derecha, abajo-derecha, abajo-izquierda].
    """
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]

    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def _transformar_perspectiva(
    imagen: np.ndarray,
    pts: np.ndarray,
    forzar_tamano_ine: bool = False,
) -> np.ndarray:
    """
    Ejecuta getPerspectiveTransform y warpPerspective sobre los 4 vertices detectados.
    Si forzar_tamano_ine=True, rectifica al formato oficial 1000x630 (1.586:1) sin recortar
    margenes adicionales para conservar completos los bordes y el codigo de barras de la INE.
    """
    rect = _ordenar_puntos_cuadrilatero(pts)
    if forzar_tamano_ine:
        centro = rect.mean(axis=0)
        rect = centro + (rect - centro) * 1.015
        h_img, w_img = imagen.shape[:2]
        rect[:, 0] = np.clip(rect[:, 0], 0, w_img - 1)
        rect[:, 1] = np.clip(rect[:, 1], 0, h_img - 1)

    (tl, tr, br, bl) = rect

    ancho_a = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    ancho_b = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    max_ancho = max(int(ancho_a), int(ancho_b))

    alto_a = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    alto_b = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    max_alto = max(int(alto_a), int(alto_b))

    max_ancho = max(max_ancho, 300)
    max_alto = max(max_alto, 200)

    if forzar_tamano_ine:
        if max_ancho >= max_alto:
            max_ancho, max_alto = 1000, 630
        else:
            max_ancho, max_alto = 630, 1000

    dst = np.array(
        [
            [0, 0],
            [max_ancho - 1, 0],
            [max_ancho - 1, max_alto - 1],
            [0, max_alto - 1],
        ],
        dtype="float32",
    )

    matriz = cv2.getPerspectiveTransform(rect, dst)
    enderezada = cv2.warpPerspective(imagen, matriz, (max_ancho, max_alto))

    return enderezada


def _mejorar_contraste_y_ruido(imagen_bgr: np.ndarray) -> np.ndarray:
    """
    Aplica mejora de contraste adaptativa CLAHE en espacio de color LAB
    y reduccion suave de ruido fastNlMeansDenoisingColored.
    """
    try:
        lab = cv2.cvtColor(imagen_bgr, cv2.COLOR_BGR2LAB)
        l_chan, a_chan, b_chan = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_mejorado = clahe.apply(l_chan)
        lab_mejorado = cv2.merge((l_mejorado, a_chan, b_chan))
        resultado = cv2.cvtColor(lab_mejorado, cv2.COLOR_LAB2BGR)

        # Reduccion suave de ruido preservando bordes de texto
        resultado = cv2.fastNlMeansDenoisingColored(resultado, None, 4, 4, 7, 15)
        return resultado
    except Exception as exc:
        logger.warning("Fallo parcial en CLAHE/Denoising, devolviendo imagen original: %s", exc)
        return imagen_bgr


def _es_proporcion_documento_valida(pts: np.ndarray) -> bool:
    """
    Verifica que el cuadrilatero tenga proporcion rectangular de credencial o carta,
    rechazando cuadrados casi perfectos (como un macro-QR interno del reverso INE).
    """
    rect = _ordenar_puntos_cuadrilatero(pts)
    (tl, tr, br, bl) = rect
    ancho = max(float(np.linalg.norm(tr - tl)), float(np.linalg.norm(br - bl)))
    alto = max(float(np.linalg.norm(bl - tl)), float(np.linalg.norm(br - tr)))
    if ancho < 50 or alto < 50:
        return False
    ratio = max(ancho, alto) / min(ancho, alto)
    # Una INE es ~1.586:1 y una hoja carta es ~1.29:1. Un QR cuadrado es ~1.0:1.
    return 1.22 <= ratio <= 2.25


def escanear_y_enderezar_documento(
    ruta_entrada: str,
    ruta_salida: str,
    forzar_horizontal: bool = False,
    omitir_recorte: bool = False,
) -> Tuple[str, dict]:
    """
    Procesa una imagen documental con OpenCV:
    1. Convierte a escala de grises, desenfoque Gaussiano y bordes Canny.
    2. Busca contornos ordenados por area.
    3. Si encuentra un cuadrilatero (approxPolyDP) >= 20% del area total, aplica homografia.
    4. Aplica CLAHE en espacio LAB y denoising suave.
    Devuelve la ruta de la imagen procesada y un diccionario de telemetria.
    """
    meta = {
        "contorno_detectado": False,
        "homografia_aplicada": False,
        "porcentaje_area_contorno": 0.0,
        "clahe_aplicado": True,
        "dimensiones_originales": [0, 0],
        "dimensiones_finales": [0, 0],
    }

    img = cv2.imread(str(ruta_entrada))
    if img is None:
        raise ValueError(f"No se pudo decodificar la imagen en: {ruta_entrada}")

    alto_orig, ancho_orig = img.shape[:2]
    meta["dimensiones_originales"] = [ancho_orig, alto_orig]

    if omitir_recorte:
        img_mejorada = _mejorar_contraste_y_ruido(img)
        alto_fin, ancho_fin = img_mejorada.shape[:2]
        meta["dimensiones_finales"] = [ancho_fin, alto_fin]
        Path(ruta_salida).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(ruta_salida), img_mejorada, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
        return str(ruta_salida), meta

    # Redimensionar copia de trabajo para deteccion de bordes estable
    escala = 1.0
    max_dim = max(alto_orig, ancho_orig)
    if max_dim > 1200:
        escala = 1200.0 / max_dim
        img_proc = cv2.resize(img, (int(ancho_orig * escala), int(alto_orig * escala)))
    else:
        img_proc = img.copy()

    area_total_proc = float(img_proc.shape[0] * img_proc.shape[1])

    # Estrategia 1: Canny SIN padding (evita detectar el borde artificial de la imagen)
    gris_sin_pad = cv2.cvtColor(img_proc, cv2.COLOR_BGR2GRAY)
    suavizada = cv2.bilateralFilter(gris_sin_pad, 9, 75, 75)
    bordes = cv2.Canny(suavizada, 35, 130)

    kernel_cierre = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
    bordes = cv2.morphologyEx(bordes, cv2.MORPH_CLOSE, kernel_cierre)
    bordes = cv2.dilate(bordes, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)), iterations=1)

    contornos, _ = cv2.findContours(bordes, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:10]

    cuadrilatero = None
    area_detectada = 0.0

    for c in contornos:
        area_c = cv2.contourArea(c)
        if area_c < (0.25 * area_total_proc) or area_c >= (0.95 * area_total_proc):
            continue
        hull = cv2.convexHull(c)
        perimetro = cv2.arcLength(hull, True)
        for eps in (0.02, 0.03, 0.04, 0.05):
            aprox = cv2.approxPolyDP(hull, eps * perimetro, True)
            if len(aprox) == 4:
                pts_cand = aprox.reshape(4, 2) / escala
                if _es_proporcion_documento_valida(pts_cand):
                    cuadrilatero = pts_cand
                    area_detectada = area_c / area_total_proc
                    break
        if cuadrilatero is not None:
            break

    # Estrategia 2: Segmentacion de tarjeta clara (canal L de LAB + Otsu) con padding negro puro (0)
    # Aisla la credencial clara de los triangulos de fondo oscuro/madera sin detectar el borde de la foto
    if cuadrilatero is None:
        pad = 28
        lab_proc = cv2.cvtColor(img_proc, cv2.COLOR_BGR2LAB)
        l_chan, _, _ = cv2.split(lab_proc)
        l_blur = cv2.GaussianBlur(l_chan, (9, 9), 0)
        umbral_otsu, _ = cv2.threshold(l_blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        # Usar un umbral ligeramente conservador para separar plastico claro de mesa/sombras
        _, binaria_sin_pad = cv2.threshold(l_blur, max(85, int(umbral_otsu * 0.92)), 255, cv2.THRESH_BINARY)
        binaria = cv2.copyMakeBorder(binaria_sin_pad, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
        binaria = cv2.morphologyEx(
            binaria, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (19, 19))
        )
        binaria = cv2.morphologyEx(
            binaria, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
        )
        conts_otsu, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        conts_otsu = sorted(conts_otsu, key=cv2.contourArea, reverse=True)[:5]

        def _convertir_pts_sin_padding(pts_pad: np.ndarray) -> np.ndarray:
            pts_sin_pad = pts_pad.astype("float32") - float(pad)
            pts_orig = pts_sin_pad / escala
            pts_orig[:, 0] = np.clip(pts_orig[:, 0], 0, ancho_orig - 1)
            pts_orig[:, 1] = np.clip(pts_orig[:, 1], 0, alto_orig - 1)
            return pts_orig

        for c in conts_otsu:
            area_c = cv2.contourArea(c)
            if area_c < (0.25 * area_total_proc):
                continue
            hull = cv2.convexHull(c)
            perimetro = cv2.arcLength(hull, True)
            for eps in (0.02, 0.03, 0.04):
                aprox = cv2.approxPolyDP(hull, eps * perimetro, True)
                if len(aprox) == 4:
                    pts_cand = _convertir_pts_sin_padding(aprox.reshape(4, 2))
                    if _es_proporcion_documento_valida(pts_cand):
                        cuadrilatero = pts_cand
                        area_detectada = min(1.0, area_c / area_total_proc)
                        break
            if cuadrilatero is not None:
                break
            rect_min = cv2.minAreaRect(hull)
            box = cv2.boxPoints(rect_min)
            area_box = float(rect_min[1][0] * rect_min[1][1])
            pts_box = _convertir_pts_sin_padding(box.reshape(4, 2))
            if area_box > 0 and (area_c / area_box) >= 0.78 and _es_proporcion_documento_valida(pts_box):
                cuadrilatero = pts_box
                area_detectada = min(1.0, area_c / area_total_proc)
                break

    if cuadrilatero is not None:
        try:
            img_enderezada = _transformar_perspectiva(
                img,
                cuadrilatero.astype("float32"),
                forzar_tamano_ine=forzar_horizontal,
            )
            meta["contorno_detectado"] = True
            meta["homografia_aplicada"] = True
            meta["porcentaje_area_contorno"] = round(area_detectada * 100.0, 2)
        except Exception as exc:
            logger.warning("Error aplicando homografia, conservando imagen completa: %s", exc)
            img_enderezada = img.copy()
    else:
        img_enderezada = img.copy()

    # Si es una credencial INE y quedo en orientacion vertical (alto > ancho), rotar a horizontal
    if forzar_horizontal and img_enderezada.shape[0] > int(img_enderezada.shape[1] * 1.15):
        img_enderezada = cv2.rotate(img_enderezada, cv2.ROTATE_90_COUNTERCLOCKWISE)
        meta["rotada_horizontal"] = True

    img_mejorada = _mejorar_contraste_y_ruido(img_enderezada)
    alto_fin, ancho_fin = img_mejorada.shape[:2]
    meta["dimensiones_finales"] = [ancho_fin, alto_fin]

    Path(ruta_salida).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ruta_salida), img_mejorada, [int(cv2.IMWRITE_JPEG_QUALITY), 95])

    return str(ruta_salida), meta
