import logging
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Tuple

import fitz  # PyMuPDF

from ai_engine.loader import get_ai_loader

logger = logging.getLogger(__name__)

CLASES_DOCUMENTALES = [
    "INE_ANVERSO",
    "INE_REVERSO",
    "ACTA_NACIMIENTO",
    "CURP",
    "COMPROBANTE_DOMICILIO",
]


def normalizar_texto_nlp(texto: str) -> str:
    """
    Elimina acentos, convierte a mayusculas y limpia caracteres de ruido
    conservando letras, numeros y espacios para el clasificador TF-IDF.
    """
    if not texto:
        return ""
    nfkd = unicodedata.normalize("NFKD", texto)
    sin_acentos = "".join([c for c in nfkd if not unicodedata.combining(c)])
    mayus = sin_acentos.upper()
    limpio = re.sub(r"[^A-Z0-9\s/\-\.]", " ", mayus)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    return limpio


def procesar_pdf_o_imagen(
    ruta_archivo: str,
    directorio_render: str,
) -> Tuple[str, str, bool]:
    """
    Si el archivo es .pdf:
    - Usa PyMuPDF (fitz) para extraer texto digital nativo.
    - Renderiza siempre la primera pagina a PNG de ultra alta resolucion (400 DPI)
      para que el pipeline visual (OpenCV, ELA, XAI) disponga de imagen auditable.
    - Si la densidad de texto nativo es >= 30 caracteres, devuelve ese texto nativo
      ademas de la imagen a 400 DPI; si es menor a 30 caracteres (PDF escaneado),
      marca que requiere ejecucion completa de EasyOCR sobre la imagen renderizada.
    """
    path_obj = Path(ruta_archivo)
    ext = path_obj.suffix.lower()

    if ext == ".pdf":
        Path(directorio_render).mkdir(parents=True, exist_ok=True)
        ruta_png_400dpi = str(Path(directorio_render) / f"{path_obj.stem}_400dpi.png")
        texto_nativo = ""

        with fitz.open(str(path_obj)) as doc:
            if len(doc) == 0:
                raise ValueError("El archivo PDF proporcionado no contiene paginas.")
            pagina = doc[0]
            texto_nativo = pagina.get_text("text").strip()
            # Renderizado a 400 DPI (factor = 400 / 72 = 5.555)
            matriz_400dpi = fitz.Matrix(400 / 72, 400 / 72)
            pix = pagina.get_pixmap(matrix=matriz_400dpi, alpha=False)
            pix.save(ruta_png_400dpi)

        es_pdf_digital = len(re.sub(r"\s+", "", texto_nativo)) >= 30
        return ruta_png_400dpi, texto_nativo, es_pdf_digital

    return str(path_obj), "", False


def ejecutar_ocr_alta_precision(
    ruta_imagen: str,
    texto_nativo_pdf: str = "",
) -> Tuple[str, List[Dict]]:
    """
    Ejecuta EasyOCR con decoder='beamsearch', beamWidth=5, detail=1
    devolviendo el texto concatenado y la lista estructurada de detecciones:
    [{"bbox": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], "texto": str, "confianza": float}].
    """
    loader = get_ai_loader()
    reader = loader.obtener_ocr_reader()

    detecciones: List[Dict] = []
    fragmentos_texto: List[str] = []

    if reader is not None:
        try:
            def _leer_imagen(origen):
                res = reader.readtext(
                    origen,
                    decoder="beamsearch",
                    beamWidth=5,
                    detail=1,
                    paragraph=False,
                )
                dets, frags = [], []
                for item in res:
                    if len(item) >= 3:
                        bbox_raw, txt, conf = item[0], str(item[1]).strip(), float(item[2])
                        if not txt:
                            continue
                        bbox_clean = [[int(pt[0]), int(pt[1])] for pt in bbox_raw]
                        dets.append({"bbox": bbox_clean, "texto": txt, "confianza": round(conf, 4)})
                        frags.append(txt)
                return dets, frags

            detecciones, fragmentos_texto = _leer_imagen(str(ruta_imagen))

            # Si la foto estaba de cabeza (180°) o girada y leyo poco texto, probar rotacion 180°
            if len(" ".join(fragmentos_texto)) < 35 and not texto_nativo_pdf:
                import cv2
                img_cv = cv2.imread(str(ruta_imagen))
                if img_cv is not None:
                    for rot_code in (cv2.ROTATE_180, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
                        img_rot = cv2.rotate(img_cv, rot_code)
                        dets_r, frags_r = _leer_imagen(img_rot)
                        if len(" ".join(frags_r)) > len(" ".join(fragmentos_texto)):
                            detecciones, fragmentos_texto = dets_r, frags_r
                            cv2.imwrite(str(ruta_imagen), img_rot, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
                            if len(" ".join(fragmentos_texto)) >= 45:
                                break
        except Exception as exc:
            logger.error("Error durante lectura EasyOCR: %s", exc)

    texto_ocr = "\n".join(fragmentos_texto).strip()

    if texto_nativo_pdf and len(texto_nativo_pdf) > len(texto_ocr):
        texto_final = f"{texto_nativo_pdf}\n{texto_ocr}".strip()
    else:
        texto_final = texto_ocr or texto_nativo_pdf

    return texto_final, detecciones


def _clasificar_por_palabras_clave_respaldo(texto_norm: str) -> Tuple[str, float, Dict[str, float]]:
    """
    Heuristica de respaldo y refuerzo semantico para clasificacion documental
    cuando los modelos .joblib no han sido entrenados o para desempate de alta precision.
    """
    patrones = {
        "INE_ANVERSO": [
            "INSTITUTO NACIONAL ELECTORAL",
            "CREDENCIAL PARA VOTAR",
            "CLAVE DE ELECTOR",
            "VIGENCIA",
            "SECCION",
            "FECHA DE NACIMIENTO",
        ],
        "INE_REVERSO": [
            "IDMEX",
            "INE",
            "INSTITUTO NACIONAL ELECTORAL",
            "FIRMA",
            "<<<",
            "<<",
            "SECRETARIA EJECUTIVA",
            "SECRETARIO EJECUTIVO",
            "ENCARGADO DEL DESPACHO",
            "ELECCIONES FEDERALES",
        ],
        "ACTA_NACIMIENTO": [
            "ACTA DE NACIMIENTO",
            "ESTADOS UNIDOS MEXICANOS",
            "REGISTRO CIVIL",
            "OFICIALIA",
            "LIBRO",
            "DATOS DE LA PERSONA REGISTRADA",
            "FECHA DE REGISTRO",
            "VIVO",
        ],
        "CURP": [
            "CLAVE UNICA DE REGISTRO DE POBLACION",
            "RENAPO",
            "SECRETARIA DE GOBERNACION",
            "CONSTANCIA DE LA CLAVE UNICA",
            "ENTIDAD DE REGISTRO",
        ],
        "COMPROBANTE_DOMICILIO": [
            "COMISION FEDERAL DE ELECTRICIDAD",
            "CFE",
            "SUMINISTRADOR DE SERVICIOS BASICOS",
            "AGUA Y DRENAJE",
            "TELMEX",
            "TOTAL A PAGAR",
            "PERIODO FACTURADO",
            "CONSUMO KWH",
            "MEDIDOR",
            "GAS NATURAL",
            "IZZI",
            "TOTALPLAY",
        ],
    }

    puntajes = {clase: 0.05 for clase in CLASES_DOCUMENTALES}
    for clase, kws in patrones.items():
        for kw in kws:
            if kw in texto_norm:
                puntajes[clase] += 1.0

    total = sum(puntajes.values())
    probs = {k: round((v / total), 4) for k, v in puntajes.items()}
    mejor_clase = max(probs, key=probs.get)
    mejor_conf = min(0.98, max(0.45, probs[mejor_clase] + 0.35))
    return mejor_clase, mejor_conf, probs


def clasificar_texto_documento(
    texto_extraido: str,
    tipo_esperado: str,
) -> Dict:
    """
    Clasifica el texto normalizado con TfidfVectorizer(ngram_range=(1, 3), sublinear_tf=True)
    + LogisticRegression(max_iter=1000) entre las 5 clases oficiales.
    Umbral minimo de confianza: 0.70.
    """
    texto_norm = normalizar_texto_nlp(texto_extraido)
    loader = get_ai_loader()
    loader.cargar_modelos_joblib()

    aviso_modelo = None
    probabilidades_dict: Dict[str, float] = {}

    if (
        loader.modelos_joblib_listos
        and loader.vectorizador_tfidf is not None
        and loader.clasificador_docs_lr is not None
        and len(texto_norm) >= 10
    ):
        X_vec = loader.vectorizador_tfidf.transform([texto_norm])
        probas = loader.clasificador_docs_lr.predict_proba(X_vec)[0]
        clases_modelo = list(loader.clasificador_docs_lr.classes_)
        for cls_name, p_val in zip(clases_modelo, probas):
            probabilidades_dict[str(cls_name)] = round(float(p_val), 4)

        clase_predicha = max(probabilidades_dict, key=probabilidades_dict.get)
        confianza = float(probabilidades_dict[clase_predicha])

        # Refuerzo semantico directo si contiene marcadores inequivocos
        clase_kw, conf_kw, _ = _clasificar_por_palabras_clave_respaldo(texto_norm)
        if clase_kw == tipo_esperado and conf_kw >= 0.75 and confianza < 0.70:
            clase_predicha = clase_kw
            confianza = max(confianza, conf_kw)

        # Marcador estructural inequivoco de zona MRZ (exclusivo de INE_REVERSO)
        texto_raw_up = (texto_extraido or "").upper()
        tiene_mrz_ine = bool(
            re.search(r"IDMEX\d*|<<|\d{6}[HM]\d{6,7}MEX|ELECCIONES\s+FEDERALES|ENCARGADO\s+DEL\s+DESPACHO", texto_raw_up)
        )
        if tiene_mrz_ine and tipo_esperado == "INE_REVERSO":
            clase_predicha = "INE_REVERSO"
            confianza = max(confianza, 0.94)
            probabilidades_dict["INE_REVERSO"] = round(confianza, 4)
    else:
        if not loader.modelos_joblib_listos:
            aviso_modelo = (
                "Modelos NLP .joblib no encontrados. "
                "Ejecute: python manage.py preparar_sistema"
            )
        clase_predicha, confianza, probabilidades_dict = _clasificar_por_palabras_clave_respaldo(
            texto_norm
        )

    coincide_tipo = bool(clase_predicha == tipo_esperado and confianza >= 0.70)

    return {
        "clase_predicha": clase_predicha,
        "tipo_esperado": tipo_esperado,
        "confianza": round(confianza * 100.0, 2),
        "confianza_decimal": round(confianza, 4),
        "umbral_minimo": 70.0,
        "coincide_tipo": coincide_tipo,
        "probabilidades": probabilidades_dict,
        "longitud_texto": len(texto_norm),
        "aviso_modelo": aviso_modelo,
    }
