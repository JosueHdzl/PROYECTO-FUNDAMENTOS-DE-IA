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

## 🚀 Características Principales

| Módulo | Funcionalidad |
| :--- | :--- |
| 📱 **Asistente KYC de 3 Etapas** | Captura guiada en móvil y escritorio vía WebRTC (`getUserMedia`) con guías SVG o carga de archivos (`JPG`, `PNG`, `PDF`). |
| 🪪 **Extracción *Zero-Typing*** | Lectura automática de Nombre, Apellidos, CURP, Fecha de Nacimiento, Edad, Sexo y Domicilio desde `INE_ANVERSO`. |
| 📐 **Rectificación Geométrica** | Detección de contornos, corrección de perspectiva homográfica, auto-orientación y mejora adaptativa CLAHE con OpenCV. |
| 🔍 **Auditoría de Calidad y Forense** | Clasificador `RandomForestClassifier` de calidad óptica + detección de manipulación por *Error Level Analysis* (ELA). |
| 🧠 **OCR + Clasificación NLP** | Extracción de texto (`PyMuPDF` + `EasyOCR`) y clasificación documental (`TfidfVectorizer` + `LogisticRegression`). |
| 🔗 **Validación Cruzada Difusa** | Cotejo automático (`RapidFuzz`) de `ACTA_NACIMIENTO` y `CURP` contra los datos ancla de la INE. |
| 🤳 **Biometría Facial Local** | Detección facial (`RetinaFace`) y comparación por embeddings de 512 dimensiones (`ArcFace` vía `DeepFace`). |
| 👁️ **IA Explicable Visual (XAI)** | Generación de imágenes auditadas y panel administrativo forense para dictamen con semáforo de integridad. |
| 🎫 **Pase Digital QR** | Emisión y verificación pública (`/verificar-pase/<folio>/`) con firma criptográfica `SHA-256`. |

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
│   └── panel_admin/            # Panel administrativo forense
├── config/                     # Configuración principal de Django (settings, urls, wsgi)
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

---

## 📸 Capturas del Funcionamiento

### 📱 Flujo Móvil del Aspirante (Onboarding KYC)

<table>
  <tr>
    <td align="center"><b>1. Bienvenida</b><br><img src="docs/screenshots/01_bienvenida.png" width="180" alt="Bienvenida"/></td>
    <td align="center"><b>2. Privacidad</b><br><img src="docs/screenshots/02_privacidad.png" width="180" alt="Privacidad"/></td>
    <td align="center"><b>3. Registro</b><br><img src="docs/screenshots/03_registro.png" width="180" alt="Registro"/></td>
    <td align="center"><b>4. Guía INE</b><br><img src="docs/screenshots/04_paso1_ine_muestra.png" width="180" alt="Guía INE"/></td>
  </tr>
  <tr>
    <td align="center"><b>5. Cámara INE Anverso</b><br><img src="docs/screenshots/05_paso1_camara_ine_anverso.jpg" width="180" alt="Cámara INE Anverso"/></td>
    <td align="center"><b>6. INE Anverso Válido</b><br><img src="docs/screenshots/06_paso1_ine_anverso_valido.png" width="180" alt="INE Anverso Válido"/></td>
    <td align="center"><b>7. Cámara INE Reverso</b><br><img src="docs/screenshots/07_paso1_camara_ine_reverso.png" width="180" alt="Cámara INE Reverso"/></td>
    <td align="center"><b>8. INE Reverso Válido</b><br><img src="docs/screenshots/08_paso1_ine_reverso_valido.jpg" width="180" alt="INE Reverso Válido"/></td>
  </tr>
  <tr>
    <td align="center"><b>9. Paso 2: Documentos</b><br><img src="docs/screenshots/09_paso2_documentos.png" width="180" alt="Documentos"/></td>
    <td align="center"><b>10. Acta Validada</b><br><img src="docs/screenshots/10_paso2_acta_valida.png" width="180" alt="Acta Validada"/></td>
    <td align="center"><b>11. CURP Validada</b><br><img src="docs/screenshots/11_paso2_curp_valida.png" width="180" alt="CURP Validada"/></td>
    <td align="center"><b>12. Domicilio y Selfie</b><br><img src="docs/screenshots/13_paso3_camara_selfie.jpg" width="180" alt="Selfie Biométrica"/></td>
  </tr>
</table>

### 🖥️ Panel Administrativo Forense y Telemetría IA

<table>
  <tr>
    <td align="center"><b>Panel de Expedientes</b><br><img src="docs/screenshots/14_admin_dashboard.jpg" width="400" alt="Panel Admin"/></td>
    <td align="center"><b>Validación INE (Anverso)</b><br><img src="docs/screenshots/15_admin_modal_ine_frente.jpg" width="400" alt="Modal INE Anverso"/></td>
  </tr>
  <tr>
    <td align="center"><b>Cotejo Biométrico Facial</b><br><img src="docs/screenshots/20_admin_modal_biometria.jpg" width="400" alt="Comparación Facial"/></td>
    <td align="center"><b>Red Neuronal Multimodal</b><br><img src="docs/screenshots/21_admin_red_neuronal.jpg" width="400" alt="Red Neuronal"/></td>
  </tr>
  <tr>
    <td align="center"><b>Estadísticas de Desempeño</b><br><img src="docs/screenshots/22_admin_estadisticas.png" width="400" alt="Estadísticas"/></td>
    <td align="center"><b>Simulación Paso a Paso del Pipeline</b><br><img src="docs/screenshots/23_admin_simulacion_pipeline.jpg" width="400" alt="Simulación Pipeline"/></td>
  </tr>
</table>

