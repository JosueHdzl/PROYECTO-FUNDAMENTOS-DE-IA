<div align="center">

# 🎓 Sistema Inteligente de Validación Documental y Biométrica

**Plataforma web *full-stack* con motor de Inteligencia Artificial 100% local para automatizar inscripciones universitarias mediante Visión por Computadora, NLP y Biometría Facial.**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Gunicorn](https://img.shields.io/badge/Gunicorn-WSGI-499848?style=for-the-badge&logo=gunicorn&logoColor=white)](https://gunicorn.org/)

[![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-Deep_Learning-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![TensorFlow](https://img.shields.io/badge/TensorFlow-2.16-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white)](https://www.tensorflow.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![EasyOCR](https://img.shields.io/badge/EasyOCR-OCR_Engine-009688?style=for-the-badge&logo=tesseract&logoColor=white)](https://github.com/JaidedAI/EasyOCR)
[![DeepFace](https://img.shields.io/badge/DeepFace-RetinaFace_%2B_ArcFace-6A1B9A?style=for-the-badge&logo=faceit&logoColor=white)](https://github.com/serengil/deepface)

</div>

---

## ✨ Descripción General

Este proyecto automatiza la recepción, auditoría forense, lectura óptica de caracteres (OCR), clasificación documental y verificación biométrica facial en vivo para expedientes de nuevo ingreso universitario. Todo el procesamiento de Inteligencia Artificial se ejecuta **100% de forma local** dentro de contenedores Docker, protegiendo la privacidad de los datos personales y biométricos sin depender de APIs externas.

---

## 🧩 Flujo del Pipeline de IA

```mermaid
flowchart LR
    A["📸 Captura WebRTC / Archivo"] --> B["📐 Scanner OpenCV"]
    B --> C["🔬 Calidad RF + Forense ELA"]
    C --> D["📝 PyMuPDF / EasyOCR + NLP"]
    D --> E["🪪 Reglas de Identidad + RapidFuzz"]
    E --> F["🤳 Biometría RetinaFace + ArcFace"]
    F --> G["👁️ Evidencia XAI + Semáforo"]
    G --> H["🎫 Pase Digital QR SHA-256"]
```

<div align="center">
  <img src="docs/screenshots/recorrido_pipeline.gif" width="860" alt="Simulación Paso a Paso del Pipeline de IA"/>
  <br><sub><i>Simulación animada de las 7 etapas: del escaneo WebRTC/PDF al expediente sellado con QR SHA-256.</i></sub>
</div>

---

## 🚀 Recorrido Funcional del Sistema

### 1️⃣ Portal de Bienvenida, Privacidad y Registro
El aspirante visualiza los 5 requisitos del expediente, acepta explícitamente los avisos de privacidad y autorización de uso de imagen, y crea su cuenta con folio único (`UTSC-2026-XXXXXX`) y persistencia de avance (`paso_actual`).

<table>
  <tr>
    <td align="center"><b>Bienvenida</b><br><img src="docs/screenshots/01_bienvenida.png" width="210" alt="Bienvenida"/></td>
    <td align="center"><b>Avisos de Privacidad</b><br><img src="docs/screenshots/02_privacidad.png" width="210" alt="Privacidad"/></td>
    <td align="center"><b>Creación de Cuenta</b><br><img src="docs/screenshots/03_registro.png" width="210" alt="Registro"/></td>
  </tr>
</table>

---

### 2️⃣ Etapa 1 — Captura Guiada de INE y Extracción *Zero-Typing*
Captura en vivo mediante WebRTC (`getUserMedia`) con guías vectoriales SVG y disparo automático al estabilizarse el encuadre (o carga de archivo). El servidor aplica rectificación homográfica con **OpenCV**, mejora CLAHE, auditoría **ELA + RandomForest**, OCR con **EasyOCR** y clasificación **TF-IDF + Regresión Logística** para extraer automáticamente nombre, CURP, fecha de nacimiento y domicilio desde `INE_ANVERSO`.

<table>
  <tr>
    <td align="center"><b>Guía Visual INE</b><br><img src="docs/screenshots/04_paso1_ine_muestra.png" width="175" alt="Guía INE"/></td>
    <td align="center"><b>Cámara INE Anverso</b><br><img src="docs/screenshots/05_paso1_camara_ine_anverso.jpg" width="175" alt="Cámara INE Anverso"/></td>
    <td align="center"><b>INE Anverso Validado</b><br><img src="docs/screenshots/06_paso1_ine_anverso_valido.png" width="175" alt="INE Anverso Válido"/></td>
    <td align="center"><b>Cámara INE Reverso</b><br><img src="docs/screenshots/07_paso1_camara_ine_reverso.png" width="175" alt="Cámara INE Reverso"/></td>
    <td align="center"><b>INE Reverso Validado</b><br><img src="docs/screenshots/08_paso1_ine_reverso_valido.jpg" width="175" alt="INE Reverso Válido"/></td>
  </tr>
</table>

---

### 3️⃣ Etapa 2 — Documentos Secundarios y Validación Cruzada
Recepción de **Acta de Nacimiento**, **Constancia CURP** y **Comprobante de Domicilio** (PDF nativo o imagen). `PyMuPDF` y `EasyOCR` extraen el texto y `RapidFuzz` valida la coincidencia de identidad contra la INE ancla, aplicando una política flexible en el comprobante de domicilio para estudiantes en arrendamiento o vivienda familiar.

<table>
  <tr>
    <td align="center"><b>Carga de Documentos</b><br><img src="docs/screenshots/09_paso2_documentos.png" width="185" alt="Documentos"/></td>
    <td align="center"><b>Acta de Nacimiento</b><br><img src="docs/screenshots/10_paso2_acta_valida.png" width="185" alt="Acta Validada"/></td>
    <td align="center"><b>Constancia CURP</b><br><img src="docs/screenshots/11_paso2_curp_valida.png" width="185" alt="CURP Validada"/></td>
    <td align="center"><b>Comprobante de Domicilio</b><br><img src="docs/screenshots/12_paso2_domicilio_valido.png" width="185" alt="Domicilio Validado"/></td>
  </tr>
</table>

---

### 4️⃣ Etapa 3 — Verificación Biométrica Facial en Vivo
Captura de selfie guiada por detección facial en tiempo real. En el servidor, **RetinaFace** extrae el rostro de la credencial INE y **ArcFace** (`DeepFace`) calcula la similitud coseno mediante embeddings de 512 dimensiones para confirmar la identidad del aspirante y emitir su Pase Digital QR con firma `SHA-256`.

<table>
  <tr>
    <td align="center" width="35%"><b>Captura Selfie WebRTC</b><br><img src="docs/screenshots/13_paso3_camara_selfie.jpg" width="210" alt="Selfie Biométrica"/></td>
    <td align="center" width="65%"><b>Cotejo Biométrico INE vs. Selfie</b><br><img src="docs/screenshots/20_admin_modal_biometria.jpg" width="460" alt="Cotejo Biométrico"/></td>
  </tr>
</table>

---

### 5️⃣ Panel Administrativo Forense
Tablero centralizado para Servicios Escolares con indicadores KPI, filtros por estatus (`APROBADO_AUTO`, `REVISION_MANUAL`, `RECHAZADO`), visor forense por documento y dictamen manual en un clic.

<table>
  <tr>
    <td align="center"><b>Tablero de Expedientes</b><br><img src="docs/screenshots/14_admin_dashboard.jpg" width="400" alt="Panel Admin"/></td>
    <td align="center"><b>Revisión INE Anverso</b><br><img src="docs/screenshots/15_admin_modal_ine_frente.jpg" width="400" alt="Modal INE Anverso"/></td>
  </tr>
  <tr>
    <td align="center"><b>Revisión INE Reverso</b><br><img src="docs/screenshots/16_admin_modal_ine_reverso.jpg" width="400" alt="Modal INE Reverso"/></td>
    <td align="center"><b>Cruce de Acta de Nacimiento</b><br><img src="docs/screenshots/17_admin_modal_acta.jpg" width="400" alt="Modal Acta"/></td>
  </tr>
  <tr>
    <td align="center"><b>Validación de Constancia CURP</b><br><img src="docs/screenshots/18_admin_modal_curp.jpg" width="400" alt="Modal CURP"/></td>
    <td align="center"><b>Política Flexible de Domicilio</b><br><img src="docs/screenshots/19_admin_modal_domicilio.jpg" width="400" alt="Modal Domicilio"/></td>
  </tr>
</table>

---

### 6️⃣ Red Neuronal Multimodal y Telemetría Estadística
Monitor en vivo de la topología de procesamiento local (inspección de cada nodo de OpenCV, Forense ELA, EasyOCR, RandomForest, TF-IDF/LR y ArcFace ResNet-100) junto con gráficas de desempeño documental, pilares de integridad y distribución del semáforo.

<div align="center">
  <img src="docs/screenshots/flujo_neuronal.gif" width="860" alt="Flujo Neuronal Multimodal Animado"/>
  <br><sub><i>Topología Neuronal Multimodal con flujo de tensores animado y métricas ejecutivas.</i></sub>
</div>

<br>

<div align="center">
  <img src="docs/screenshots/22_admin_estadisticas.png" width="860" alt="Métricas y Distribución Semáforo"/>
  <br><sub><i>Desempeño por tipo documental, pilares del índice de integridad y distribución del semáforo.</i></sub>
</div>

---

## 🛠️ Stack Tecnológico

### Backend y Base de Datos
![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.0--5.1-092E20?style=flat-square&logo=django&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat-square&logo=mysql&logoColor=white)
![phpMyAdmin](https://img.shields.io/badge/phpMyAdmin-Latest-6C78AF?style=flat-square&logo=phpmyadmin&logoColor=white)
![Gunicorn](https://img.shields.io/badge/Gunicorn-WSGI-499848?style=flat-square&logo=gunicorn&logoColor=white)
![WhiteNoise](https://img.shields.io/badge/WhiteNoise-Static_Files-4B5563?style=flat-square)

### Visión por Computadora, ML y Biometría
![OpenCV](https://img.shields.io/badge/OpenCV-4.9+-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4+-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.2+-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)
![TensorFlow](https://img.shields.io/badge/TensorFlow-2.16+-FF6F00?style=flat-square&logo=tensorflow&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10+-0097A7?style=flat-square&logo=google&logoColor=white)
![EasyOCR](https://img.shields.io/badge/EasyOCR-1.7+-009688?style=flat-square)
![DeepFace](https://img.shields.io/badge/DeepFace-0.0.92+-6A1B9A?style=flat-square)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-1.24+-D32F2F?style=flat-square)

### Infraestructura y Despliegue
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=flat-square&logo=docker&logoColor=white)
![OpenSSL](https://img.shields.io/badge/OpenSSL-HTTPS_WebRTC-721412?style=flat-square&logo=openssl&logoColor=white)

---

## 📁 Estructura del Proyecto

```text
PROYECTO-FUNDAMENTOS-DE-IA/
├── ai_engine/                  # Motor de IA local (CV, OCR/NLP, Biometría, ELA, XAI)
│   ├── biometrics.py           # Cotejo facial (RetinaFace + ArcFace)
│   ├── forensics.py            # Calidad óptica (RandomForest) y análisis ELA
│   ├── identity_rules.py       # Extracción Zero-Typing y validación cruzada
│   ├── loader.py               # Carga de imágenes y PDFs (PyMuPDF)
│   ├── ocr_classifier.py       # EasyOCR + clasificador NLP (TF-IDF + LR)
│   ├── pipeline.py             # Orquestador del flujo de análisis
│   ├── scanner.py              # Detección de contornos, homografía y CLAHE
│   └── xai_visualizer.py       # Generación de evidencias visuales XAI
├── apps/
│   ├── aspirantes/             # Portal público, flujo KYC y modelos de expediente
│   └── panel_admin/            # Panel administrativo forense y telemetría
├── config/                     # Configuración principal de Django (settings, urls, wsgi)
├── docs/screenshots/           # Capturas del flujo KYC y panel administrativo
├── ml_models/                  # Modelos serializados (.joblib) preentrenados
├── static/                     # Archivos estáticos fuente (CSS, JS, imágenes)
├── templates/                  # Plantillas HTML (aspirantes y panel_admin)
├── training/                   # Dataset sintético y scripts de entrenamiento
├── docker-compose.yml          # Orquestación de MySQL, phpMyAdmin y Django
├── Dockerfile                  # Imagen de la aplicación Django + dependencias de IA
├── entrypoint.sh               # Inicialización de DB, SSL local, migraciones y servidores
├── manage.py
└── requirements.txt
```

---

## 🐳 Despliegue Rápido con Docker

### Prerrequisitos
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) con Docker Compose v2

### Pasos de ejecución

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/JosueHdzl/PROYECTO-FUNDAMENTOS-DE-IA.git
   cd PROYECTO-FUNDAMENTOS-DE-IA
   ```

2. **Configurar variables de entorno:**
   ```bash
   cp .env.example .env
   ```
   Edita `.env` con tus contraseñas de MySQL y clave secreta de Django.

3. **Construir y levantar los contenedores:**
   ```bash
   docker compose up -d --build
   ```
   > En el primer arranque, `entrypoint.sh` espera a que MySQL esté saludable, genera certificados SSL locales en `certs/`, ejecuta las migraciones y recolecta los archivos estáticos.

4. **Servicios disponibles:**

| Servicio | URL / Puerto | Descripción |
| :--- | :--- | :--- |
| 🌐 **App Web (HTTP)** | `http://localhost:8000` | Servidor de desarrollo Django |
| 🔒 **App Web (HTTPS)** | `https://localhost:8443` | Servidor Gunicorn SSL (requerido para cámara WebRTC en móviles) |
| 🗄️ **phpMyAdmin** | `http://localhost:8081` | Administrador visual de MySQL |
| 🐬 **MySQL 8.0** | `localhost:3307` | Base de datos (`inscripcion_ia_db`) |

---

## 🧪 Entrenamiento de Modelos (Opcional)

El repositorio incluye los artefactos ya entrenados en `ml_models/`. Si deseas regenerar el dataset sintético y reentrenar los modelos:

```bash
python training/generar_sinteticos.py
python training/entrenar_modelos.py
```
