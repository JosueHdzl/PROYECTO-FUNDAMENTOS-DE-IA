import json
import random
import string
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
from faker import Faker
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas as pdf_canvas

BASE_DIR = Path(__file__).resolve().parent.parent
TRAINING_DIR = BASE_DIR / "training"
DATASET_DIR = TRAINING_DIR / "dataset_sintetico"
MUESTRAS_DEMO_DIR = TRAINING_DIR / "muestras_demo"

fake = Faker("es_MX")
Faker.seed(42)
random.seed(42)
np.random.seed(42)

ENTIDADES_CURP = ["NL", "CM", "JC", "VZ", "GT", "CH", "CL", "SL", "TM", "DF"]
PROVEEDORES_SERVICIOS = [
    ("COMISION FEDERAL DE ELECTRICIDAD", "CFE SUMINISTRADOR DE SERVICIOS BASICOS", "CONSUMO KWH"),
    ("SERVICIOS DE AGUA Y DRENAJE DE MONTERREY I.P.D.", "RECIBO DE AGUA POTABLE Y ALCANTARILLADO", "MEDIDOR M3"),
    ("TELEFONOS DE MEXICO S.A.B. DE C.V.", "TELMEX RECIBO TELEFONICO E INTERNET INFINITUM", "RENTA MENSUAL"),
    ("GAS NATURAL NATURGY MEXICO S.A. DE C.V.", "ESTADO DE CUENTA SUMINISTRO DE GAS NATURAL", "CONSUMO M3"),
]


def _generar_curp_realista(
    ap_paterno: str,
    ap_materno: str,
    nombre: str,
    fecha_nac: date,
    sexo: str,
    entidad: str = "NL",
) -> str:
    """
    Construye una CURP mexicana de 18 caracteres que cumple estrictamente
    con la expresion regular [A-Z]{4}\\d{6}[HM][A-Z]{5}[0-9A-Z]\\d.
    """
    def limpiar(s: str) -> str:
        s_up = "".join(c for c in s.upper() if c in string.ascii_uppercase)
        return s_up if len(s_up) >= 3 else (s_up + "XXX")

    p = limpiar(ap_paterno)
    m = limpiar(ap_materno)
    n = limpiar(nombre)

    vocales = [c for c in p[1:] if c in "AEIOU"]
    primera_vocal = vocales[0] if vocales else "A"
    prefijo4 = f"{p[0]}{primera_vocal}{m[0]}{n[0]}"

    fecha6 = fecha_nac.strftime("%y%m%d")
    letra_sexo = "H" if sexo.upper().startswith("H") else "M"

    def cons_interna(s: str) -> str:
        cons = [c for c in s[1:] if c not in "AEIOU"]
        return cons[0] if cons else "X"

    c1, c2, c3 = cons_interna(p), cons_interna(m), cons_interna(n)
    penultimo = random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") if fecha_nac.year >= 2000 else str(random.randint(0, 9))
    ultimo = str(random.randint(0, 9))

    return f"{prefijo4}{fecha6}{letra_sexo}{entidad}{c1}{c2}{c3}{penultimo}{ultimo}"


def _generar_identidad_ficticia() -> Dict:
    sexo = random.choice(["HOMBRE", "MUJER"])
    nombre = fake.first_name_male() if sexo == "HOMBRE" else fake.first_name_female()
    ap1 = fake.last_name()
    ap2 = fake.last_name()
    dias_atras = random.randint(18 * 365, 29 * 365)
    fecha_nac = date(2026, 1, 1) - timedelta(days=dias_atras)
    entidad = random.choice(ENTIDADES_CURP)
    curp = _generar_curp_realista(ap1, ap2, nombre, fecha_nac, sexo, entidad)
    calle = fake.street_name().upper()
    numero = random.randint(100, 999)
    colonia = random.choice(["COL. CENTRO", "COL. LA FAMA", "COL. INDUSTRIAL", "COL. CUMBRES", "COL. SAN GILBERTO"])
    cp = random.randint(66100, 66399)
    domicilio = f"CALLE {calle} {numero}, {colonia}, SANTA CATARINA, N.L. C.P. {cp}"
    vigencia = random.randint(2026, 2034)
    seccion = f"{random.randint(1000, 2999):04d}"
    clave_elector = "".join(random.choices(string.ascii_uppercase + string.digits, k=18))

    return {
        "nombre_completo": f"{ap1.upper()} {ap2.upper()} {nombre.upper()}",
        "curp": curp,
        "fecha_nacimiento": fecha_nac.strftime("%d/%m/%Y"),
        "fecha_iso": fecha_nac.strftime("%Y-%m-%d"),
        "sexo": sexo,
        "domicilio": domicilio,
        "vigencia": vigencia,
        "seccion": seccion,
        "clave_elector": clave_elector,
    }


def generar_texto_por_clase(clase: str, ident: Dict) -> str:
    """
    Genera el texto sintetico rico en vocabulario oficial mexicano para cada una de las 5 clases,
    respetando la estructura real de los Modelos G/H del INE.
    """
    partes_nom = ident["nombre_completo"].split()
    ap_pat = partes_nom[0] if len(partes_nom) >= 1 else "GOMEZ"
    ap_mat = partes_nom[1] if len(partes_nom) >= 2 else "VELAZQUEZ"
    nom_pila = " ".join(partes_nom[2:]) if len(partes_nom) >= 3 else "MARGARITA"

    partes_dom = [s.strip() for s in ident["domicilio"].split(",")]
    dom_l1 = partes_dom[0] if len(partes_dom) >= 1 else "VIAD. TLALPAN 100"
    dom_l2 = partes_dom[1] if len(partes_dom) >= 2 else "COL. ARENAL TEPEPAN, 14610"
    dom_l3 = partes_dom[2] if len(partes_dom) >= 3 else "TLALPAN, CDMX"

    if clase == "INE_ANVERSO":
        anio_ini = ident["vigencia"] - 10
        return (
            f"ESTADOS UNIDOS MEXICANOS MEXICO INSTITUTO NACIONAL ELECTORAL\n"
            f"CREDENCIAL PARA VOTAR\n"
            f"NOMBRE SEXO {ident['sexo'][0]}\n"
            f"{ap_pat}\n"
            f"{ap_mat}\n"
            f"{nom_pila}\n"
            f"DOMICILIO\n"
            f"{dom_l1}\n"
            f"{dom_l2}\n"
            f"{dom_l3}\n"
            f"CLAVE DE ELECTOR {ident['clave_elector']}\n"
            f"CURP {ident['curp']} ANO DE REGISTRO 2019 03\n"
            f"FECHA DE NACIMIENTO {ident['fecha_nacimiento']} SECCION {ident['seccion']} VIGENCIA {anio_ini} - {ident['vigencia']}"
        )

    if clase == "INE_REVERSO":
        codigo_cic = "".join(random.choices(string.digits, k=10))
        ocr_num = "".join(random.choices(string.digits, k=13))
        mrz_l3 = f"{ap_pat}<{ap_mat}<<{nom_pila.replace(' ', '<')}"[:30].ljust(30, "<")
        return (
            f"ELECCIONES FEDERALES LOCALES Y EXTRAORDINARIAS INE\n"
            f"MEXICO INSTITUTO NACIONAL ELECTORAL\n"
            f"ENCARGADO DEL DESPACHO DE LA SECRETARIA EJECUTIVA\n"
            f"LA SECRETARIA EJECUTIVA DEL INSTITUTO NACIONAL ELECTORAL\n"
            f"D004579\n"
            f"IDMEX{codigo_cic}<<{ocr_num}\n"
            f"{ident['curp'][4:10]}9{ident['sexo'][0]}3312315MEX<<00<<07143<2\n"
            f"{mrz_l3}"
        )

    if clase == "ACTA_NACIMIENTO":
        folio_acta = random.randint(1000000, 9999999)
        oficialia = random.randint(1, 14)
        libro = random.randint(1, 20)
        return (
            f"ESTADOS UNIDOS MEXICANOS\n"
            f"ACTA DE NACIMIENTO\n"
            f"DIRECCION GENERAL DEL REGISTRO CIVIL DEL ESTADO DE NUEVO LEON\n"
            f"FOLIO {folio_acta} OFICIALIA {oficialia:02d} LIBRO {libro} ACTA {random.randint(100, 999)}\n"
            f"CLAVE UNICA DE REGISTRO DE POBLACION {ident['curp']}\n"
            f"DATOS DE LA PERSONA REGISTRADA\n"
            f"NOMBRE {ident['nombre_completo']}\n"
            f"SEXO {ident['sexo']} FECHA DE NACIMIENTO {ident['fecha_nacimiento']}\n"
            f"LUGAR DE NACIMIENTO SANTA CATARINA NUEVO LEON MEXICO\n"
            f"PRESENTADO VIVO CERTIFICACION ELECTRONICA DEL REGISTRO CIVIL"
        )

    if clase == "CURP":
        folio_renapo = random.randint(100000000, 999999999)
        return (
            f"SECRETARIA DE GOBERNACION SEGOB\n"
            f"REGISTRO NACIONAL DE POBLACION RENAPO\n"
            f"CONSTANCIA DE LA CLAVE UNICA DE REGISTRO DE POBLACION\n"
            f"CLAVE UNICA DE REGISTRO DE POBLACION CURP\n"
            f"{ident['curp']}\n"
            f"NOMBRE {ident['nombre_completo']}\n"
            f"FOLIO {folio_renapo} ENTIDAD DE REGISTRO NUEVO LEON\n"
            f"FECHA DE INSCRIPCION 14/03/2020 CURP CERTIFICADA VERIFICADA CON EL REGISTRO CIVIL"
        )

    if clase == "COMPROBANTE_DOMICILIO":
        empresa, subtitulo, unidad = random.choice(PROVEEDORES_SERVICIOS)
        total = random.randint(180, 1450)
        servicio_no = "".join(random.choices(string.digits, k=12))
        return (
            f"{empresa}\n"
            f"{subtitulo}\n"
            f"TITULAR DEL SERVICIO {fake.name().upper()}\n"
            f"DOMICILIO DE SUMINISTRO {ident['domicilio']}\n"
            f"NO. DE SERVICIO {servicio_no} MEDIDOR {random.randint(100000, 999999)}\n"
            f"PERIODO FACTURADO ENE 2026 - MAR 2026 {unidad} {random.randint(85, 420)}\n"
            f"TOTAL A PAGAR ${total}.00 MONEDA NACIONAL FECHA LIMITE DE PAGO 28/11/2026"
        )

    return ""


def _renderizar_lienzo_documento_nitido(texto: str, clase: str, ancho: int = 860, alto: int = 560) -> np.ndarray:
    """
    Dibuja un documento sintetico de alto contraste con estructura tipografica limpia,
    recuadros institucionales, codigo simulado y retrato sintetico si es INE_ANVERSO.
    """
    img = Image.new("RGB", (ancho, alto), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)

    # Marco perimetral del documento
    draw.rectangle([16, 16, ancho - 16, alto - 16], fill=(255, 255, 255), outline=(30, 58, 138), width=3)
    draw.rectangle([16, 16, ancho - 16, 76], fill=(15, 23, 42))

    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    lineas = texto.splitlines()
    encabezado = lineas[0] if lineas else clase
    draw.text((34, 38), encabezado, fill=(255, 255, 255), font=font)

    offset_x = 38
    if clase == "INE_ANVERSO":
        # Retrato facial sintetico en el tercio izquierdo
        draw.rectangle([38, 105, 225, 375], fill=(226, 232, 240), outline=(71, 85, 105), width=2)
        draw.ellipse([82, 140, 180, 245], fill=(148, 163, 184), outline=(51, 65, 85), width=2)
        draw.rectangle([62, 255, 200, 365], fill=(100, 116, 139))
        offset_x = 250

    y_cursor = 105
    for idx, linea in enumerate(lineas[1:]):
        color_txt = (15, 23, 42) if idx % 2 == 0 else (51, 65, 85)
        draw.text((offset_x, y_cursor), linea, fill=color_txt, font=font)
        # Lineas finas de contraste para generar gradientes Sobel/Laplaciano realistas
        draw.line([(offset_x, y_cursor + 18), (ancho - 45, y_cursor + 18)], fill=(203, 213, 225), width=1)
        y_cursor += 34

    #Patron de seguridad / codigo QR inferior simulado
    for gx in range(ancho - 140, ancho - 40, 8):
        for gy in range(alto - 130, alto - 35, 8):
            if (gx + gy) % 16 == 0:
                draw.rectangle([gx, gy, gx + 5, gy + 5], fill=(15, 23, 42))

    arr_rgb = np.array(img, dtype=np.uint8)
    return cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2BGR)


def _degradar_imagen_opencv(imagen_bgr: np.ndarray, modo: int) -> np.ndarray:
    """
    Aplica degradaciones opticas severas con OpenCV para entrenar el modelo de calidad:
    0: Desenfoque gaussiano severo (fuera de foco)
    1: Motion blur direccional (trepidacion de mano)
    2: Reflejo de flash sobreexpuesto (> 245)
    3: Sombra oscura / subexposicion (< 15)
    4: Ruido sal y pimienta + desenfoque medio
    """
    img = imagen_bgr.copy()
    h, w = img.shape[:2]

    if modo == 0:
        return cv2.GaussianBlur(img, (25, 25), 7.5)

    if modo == 1:
        ksize = 23
        kernel_motion = np.zeros((ksize, ksize), dtype=np.float32)
        kernel_motion[int((ksize - 1) / 2), :] = np.ones(ksize, dtype=np.float32)
        kernel_motion /= ksize
        return cv2.filter2D(img, -1, kernel_motion)

    if modo == 2:
        # Sobreexposicion severa por flash + perdida de contraste
        deslavada = cv2.GaussianBlur(img, (15, 15), 4.0)
        sobre = cv2.convertScaleAbs(deslavada, alpha=1.35, beta=135)
        cv2.circle(sobre, (w // 2, h // 2), int(min(w, h) * 0.42), (255, 255, 255), -1)
        return sobre

    if modo == 3:
        # Subexposicion extrema (foto en oscuridad)
        oscura = cv2.convertScaleAbs(img, alpha=0.07, beta=2)
        return cv2.GaussianBlur(oscura, (13, 13), 3.0)

    # Modo 4: Desenfoque combinado con bajo contraste
    borrosa = cv2.GaussianBlur(img, (19, 19), 5.5)
    gris_plano = cv2.convertScaleAbs(borrosa, alpha=0.25, beta=95)
    return gris_plano


def generar_archivos_demo_pdf_e_imagenes(ident_demo: Dict) -> None:
    """
    Genera un kit completo de 5 documentos de demostracion listos para probar en la UI
    (incluyendo PDF de CURP con ReportLab e imagenes JPG de INE, Acta y Comprobante CFE)
    en training/muestras_demo/.
    """
    MUESTRAS_DEMO_DIR.mkdir(parents=True, exist_ok=True)

    for clase in ["INE_ANVERSO", "INE_REVERSO", "ACTA_NACIMIENTO", "CURP", "COMPROBANTE_DOMICILIO"]:
        texto = generar_texto_por_clase(clase, ident_demo)
        img_bgr = _renderizar_lienzo_documento_nitido(texto, clase)
        ruta_jpg = MUESTRAS_DEMO_DIR / f"demo_{clase.lower()}.jpg"
        cv2.imwrite(str(ruta_jpg), img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 95])

    # Generar tambien un PDF nativo oficial con ReportLab para CURP
    ruta_pdf_curp = MUESTRAS_DEMO_DIR / "demo_curp_oficial.pdf"
    c = pdf_canvas.Canvas(str(ruta_pdf_curp), pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, 730, "ESTADOS UNIDOS MEXICANOS - SECRETARIA DE GOBERNACION")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, 705, "REGISTRO NACIONAL DE POBLACION (RENAPO)")
    c.drawString(50, 680, "CONSTANCIA DE LA CLAVE UNICA DE REGISTRO DE POBLACION")
    c.setFont("Helvetica", 11)
    c.drawString(50, 640, f"CLAVE CURP: {ident_demo['curp']}")
    c.drawString(50, 615, f"NOMBRE COMPLETO: {ident_demo['nombre_completo']}")
    c.drawString(50, 590, f"FECHA DE NACIMIENTO: {ident_demo['fecha_nacimiento']}   SEXO: {ident_demo['sexo']}")
    c.drawString(50, 565, "ENTIDAD DE REGISTRO: NUEVO LEON - CURP CERTIFICADA")
    c.save()


def ejecutar_generacion_sintetica() -> Tuple[List[Dict], List[Tuple[List[float], int]]]:
    """
    1. Genera 1,000 documentos sinteticos realistas (200 por cada una de las 5 clases:
       INE_ANVERSO, INE_REVERSO, ACTA_NACIMIENTO, CURP, COMPROBANTE_DOMICILIO)
       usando Faker('es_MX'), ReportLab y Pillow.
    2. Genera 600 imagenes de prueba de calidad (300 nitidas y bien iluminadas vs
       300 degradadas con OpenCV) y extrae sus vectores de 6 caracteristicas.
    Guarda el dataset consolidado en training/dataset_sintetico/dataset_generado.json.
    """
    from ai_engine.forensics import extraer_6_caracteristicas_calidad

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    clases = [
        "INE_ANVERSO",
        "INE_REVERSO",
        "ACTA_NACIMIENTO",
        "CURP",
        "COMPROBANTE_DOMICILIO",
    ]

    print("[UTSC-TRAINING] Generando 1,000 documentos sinteticos (200 por cada una de las 5 clases)...")
    documentos_nlp: List[Dict] = []
    ident_demo = None

    for clase in clases:
        for i in range(200):
            ident = _generar_identidad_ficticia()
            if ident_demo is None:
                ident_demo = ident
            texto = generar_texto_por_clase(clase, ident)
            # Variacion natural de ruido OCR simulado en 15% de las muestras
            if i % 7 == 0:
                texto = texto.replace("O", "0", 1)
            documentos_nlp.append(
                {
                    "id": f"{clase}_{i+1:03d}",
                    "clase": clase,
                    "texto": texto,
                }
            )

    if ident_demo:
        generar_archivos_demo_pdf_e_imagenes(ident_demo)

    print("[UTSC-TRAINING] Generando 600 imagenes de calidad optica (300 nitidas vs 300 degradadas)...")
    muestras_calidad: List[Dict] = []

    # 300 imagenes nitidas (etiqueta = 1)
    for i in range(300):
        clase_rnd = clases[i % len(clases)]
        ident = _generar_identidad_ficticia()
        texto = generar_texto_por_clase(clase_rnd, ident)
        img_nitida = _renderizar_lienzo_documento_nitido(texto, clase_rnd)
        # Variacion leve de brillo normal de oficina
        alpha_norm = random.uniform(0.92, 1.08)
        beta_norm = random.randint(-10, 10)
        img_nitida = cv2.convertScaleAbs(img_nitida, alpha=alpha_norm, beta=beta_norm)
        feats = extraer_6_caracteristicas_calidad(img_nitida)
        muestras_calidad.append({"features": feats, "label": 1, "tipo": "NITIDA"})

    # 300 imagenes degradadas (etiqueta = 0)
    for i in range(300):
        clase_rnd = clases[i % len(clases)]
        ident = _generar_identidad_ficticia()
        texto = generar_texto_por_clase(clase_rnd, ident)
        img_base = _renderizar_lienzo_documento_nitido(texto, clase_rnd)
        modo_deg = i % 5
        img_degradada = _degradar_imagen_opencv(img_base, modo_deg)
        feats = extraer_6_caracteristicas_calidad(img_degradada)
        muestras_calidad.append({"features": feats, "label": 0, "tipo": f"DEGRADADA_MODO_{modo_deg}"})

    ruta_json = DATASET_DIR / "dataset_generado.json"
    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "total_documentos_nlp": len(documentos_nlp),
                "total_imagenes_calidad": len(muestras_calidad),
                "documentos_nlp": documentos_nlp,
                "muestras_calidad": muestras_calidad,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"[UTSC-TRAINING] Dataset sintetico guardado en: {ruta_json}")
    return documentos_nlp, muestras_calidad


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(BASE_DIR))
    ejecutar_generacion_sintetica()
