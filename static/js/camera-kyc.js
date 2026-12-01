/* ==========================================================================
   SISTEMA DE CAPTURA BANCARIA AUTOMATICA Y MARCOS GUIA SVG (camera-kyc.js)
   - Deteccion local en tiempo real sobre Canvas 2D (brillo, nitidez Laplaciana,
     estabilidad inter-frame, presencia de rostro YCbCr / FaceDetector o
     densidad documental dentro del marco guia).
   - Transicion automatica de estados:
     * BUSCANDO (azul): guia al usuario ("Centra tu rostro...", "Poca luz...", etc.)
     * ENCUADRADO (verde): "No te muevas..." + barra de estabilidad
     * CAPTURA AUTOMATICA: destello de obturador + JPEG 95% al completar estabilidad
   - Boton manual conservado como respaldo inmediato.
   ========================================================================== */

(function () {
  "use strict";

  let activeStream = null;
  let currentFacingMode = "environment";
  let currentTargetDocType = null;
  let currentCallbackOnCapture = null;

  // Estado del motor de auto-encuadre
  let autoLoopTimer = null;
  let autoCaptureTriggered = false;
  let prevSampleGray = null;
  let stabilityScore = 0;
  let nativeFaceDetector = null;
  let analysisCanvas = null;
  let analysisCtx = null;

  if (typeof window !== "undefined" && "FaceDetector" in window) {
    try {
      nativeFaceDetector = new window.FaceDetector({ fastMode: true, maxDetectedFaces: 2 });
    } catch (_) {
      nativeFaceDetector = null;
    }
  }

  const LEYENDAS_GUIA = {
    INE_ANVERSO: "Coloca el frente de tu INE dentro del marco",
    INE_REVERSO: "Coloca el reverso de tu INE dentro del marco",
    ACTA_NACIMIENTO: "Encuadra el Acta de Nacimiento completa",
    CURP: "Alinea tu constancia CURP dentro del marco",
    COMPROBANTE_DOMICILIO: "Encuadra el recibo de domicilio legible",
    SELFIE_BIOMETRICA: "Centra tu rostro dentro del ovalo"
  };

  function obtenerSvgOverlayPorTipo(tipoDocumento) {
    if (tipoDocumento === "INE_ANVERSO") {
      return `
        <div id="utsc-camera-guide-box" class="cam-guide-box" style="position:relative; width:min(92%, 560px); aspect-ratio:1.586 / 1; border-radius:16px; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.76);">
          <svg viewBox="0 0 580 366" width="100%" height="100%" style="display:block;">
            <rect class="cam-guide-stroke" x="2" y="2" width="576" height="362" rx="16" fill="none" stroke="#3B82F6" stroke-width="3" stroke-dasharray="12 6"/>
            <path class="cam-guide-corners" d="M2 38 V2 H38 M542 2 H578 V38 M578 328 V364 H542 M38 364 H2 V328" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round"/>
            <g opacity="0.45" stroke="#FFFFFF" fill="none" stroke-width="1.5">
              <circle cx="62" cy="40" r="21" stroke="#93C5FD"/>
              <rect x="96" y="18" width="460" height="42" rx="6"/>
              <text x="326" y="37" text-anchor="middle" fill="#FFFFFF" font-size="12" font-family="monospace" stroke="none">MEXICO · INSTITUTO NACIONAL ELECTORAL</text>
              <text x="326" y="52" text-anchor="middle" fill="#BFDBFE" font-size="10" font-family="monospace" stroke="none">CREDENCIAL PARA VOTAR</text>
              <rect x="32" y="86" width="136" height="186" rx="8" stroke="#3B82F6" stroke-width="2"/>
              <circle cx="100" cy="146" r="28"/>
              <path d="M52 256 C52 214, 148 214, 148 256"/>
              <rect x="38" y="286" width="124" height="32" rx="4" stroke-dasharray="4 3"/>
              <text x="100" y="306" text-anchor="middle" fill="#BFDBFE" font-size="9" font-family="monospace" stroke="none">FIRMA</text>
              <rect x="478" y="106" width="76" height="102" rx="6" stroke-dasharray="3 3"/>
              <text x="186" y="96" fill="#93C5FD" font-size="9" font-family="monospace" stroke="none">NOMBRE</text>
              <line x1="186" y1="110" x2="385" y2="110"/>
              <line x1="186" y1="126" x2="405" y2="126"/>
              <text x="186" y="170" fill="#93C5FD" font-size="9" font-family="monospace" stroke="none">DOMICILIO</text>
              <line x1="186" y1="184" x2="435" y2="184"/>
              <line x1="186" y1="200" x2="455" y2="200"/>
              <rect x="186" y="234" width="368" height="22" rx="4" stroke="#3B82F6"/>
              <rect x="186" y="266" width="368" height="54" rx="4" stroke="#3B82F6"/>
            </g>
          </svg>
          <div class="cam-auto-progress-track"><div id="utsc-cam-progress-bar" class="cam-auto-progress-fill"></div></div>
        </div>
      `;
    }

    if (tipoDocumento === "INE_REVERSO") {
      return `
        <div id="utsc-camera-guide-box" class="cam-guide-box" style="position:relative; width:min(92%, 560px); aspect-ratio:1.586 / 1; border-radius:16px; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.76);">
          <svg viewBox="0 0 580 366" width="100%" height="100%" style="display:block;">
            <rect class="cam-guide-stroke" x="2" y="2" width="576" height="362" rx="16" fill="none" stroke="#3B82F6" stroke-width="3" stroke-dasharray="12 6"/>
            <path class="cam-guide-corners" d="M2 38 V2 H38 M542 2 H578 V38 M578 328 V364 H542 M38 364 H2 V328" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round"/>
            <g opacity="0.45" stroke="#FFFFFF" fill="none" stroke-width="1.5">
              <rect x="24" y="18" width="125" height="28" rx="3"/>
              <rect x="484" y="18" width="72" height="28" rx="4"/>
              <rect x="24" y="62" width="182" height="182" rx="6" stroke="#3B82F6" stroke-width="2"/>
              <rect x="218" y="62" width="182" height="182" rx="6" stroke="#3B82F6" stroke-width="2"/>
              <rect x="468" y="62" width="88" height="88" rx="6" stroke="#3B82F6"/>
              <rect x="24" y="262" width="532" height="82" rx="6" stroke="#3B82F6"/>
              <text x="290" y="306" text-anchor="middle" fill="#BFDBFE" font-size="10.5" font-family="monospace" stroke="none">ZONA MRZ · IDMEX</text>
            </g>
          </svg>
          <div class="cam-auto-progress-track"><div id="utsc-cam-progress-bar" class="cam-auto-progress-fill"></div></div>
        </div>
      `;
    }

    if (tipoDocumento === "SELFIE_BIOMETRICA") {
      return `
        <div id="utsc-camera-guide-box" class="cam-guide-box cam-guide-oval" style="position:relative; width:min(74%, 300px); aspect-ratio:1 / 1.28; border-radius:50%; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.78); border:3.5px dashed #3B82F6;">
          <svg viewBox="0 0 300 384" width="100%" height="100%" style="display:block;">
            <ellipse class="cam-oval-progress-ring" cx="150" cy="192" rx="146" ry="188" fill="none" stroke="#10B981" stroke-width="5" stroke-dasharray="1055" stroke-dashoffset="1055" stroke-linecap="round"/>
            <g opacity="0.40" stroke="#FFFFFF" stroke-width="1.4" fill="none">
              <line x1="40" y1="150" x2="260" y2="150" stroke-dasharray="5 5"/>
              <line x1="150" y1="30" x2="150" y2="354" stroke-dasharray="5 5"/>
              <circle cx="105" cy="150" r="14" stroke="#3B82F6"/>
              <circle cx="195" cy="150" r="14" stroke="#3B82F6"/>
            </g>
          </svg>
        </div>
      `;
    }

    // ACTA_NACIMIENTO, CURP y COMPROBANTE_DOMICILIO (Aspect Ratio carta vertical 1:1.35)
    return `
      <div id="utsc-camera-guide-box" class="cam-guide-box" style="position:relative; width:min(82%, 340px); max-height:78%; aspect-ratio:1 / 1.35; border-radius:12px; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.76);">
        <svg viewBox="0 0 330 444" width="100%" height="100%" style="display:block;">
          <rect class="cam-guide-stroke" x="2" y="2" width="326" height="440" rx="10" fill="none" stroke="#3B82F6" stroke-width="3" stroke-dasharray="10 5"/>
          <path class="cam-guide-corners" d="M2 34 V2 H34 M296 2 H328 V34 M328 410 V442 H296 M34 442 H2 V410" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round"/>
          <g opacity="0.38" stroke="#FFFFFF" fill="none" stroke-width="1.5">
            <rect x="24" y="24" width="282" height="42" rx="6"/>
            <rect x="24" y="84" width="282" height="235" rx="6"/>
            <line x1="42" y1="130" x2="288" y2="130"/>
            <line x1="42" y1="175" x2="288" y2="175"/>
            <line x1="42" y1="220" x2="245" y2="220"/>
            <rect x="24" y="338" width="75" height="75" rx="6" stroke="#3B82F6"/>
          </g>
        </svg>
        <div class="cam-auto-progress-track"><div id="utsc-cam-progress-bar" class="cam-auto-progress-fill"></div></div>
      </div>
    `;
  }

  function calcularCoordenadasGuia(videoEl, guideEl) {
    const vw = videoEl.videoWidth || 1280;
    const vh = videoEl.videoHeight || 720;
    if (!guideEl || videoEl.clientWidth <= 0 || videoEl.clientHeight <= 0) {
      return { sx: 0, sy: 0, sw: vw, sh: vh, vw, vh };
    }

    const vRect = videoEl.getBoundingClientRect();
    const gRect = guideEl.getBoundingClientRect();
    const scale = Math.max(vRect.width / vw, vRect.height / vh);
    const renderedW = vw * scale;
    const renderedH = vh * scale;
    const offsetX = (renderedW - vRect.width) / 2;
    const offsetY = (renderedH - vRect.height) / 2;

    const relLeft = (gRect.left - vRect.left) + offsetX;
    const relTop = (gRect.top - vRect.top) + offsetY;

    const sx = Math.max(0, Math.round(relLeft / scale));
    const sy = Math.max(0, Math.round(relTop / scale));
    const sw = Math.min(vw - sx, Math.round(gRect.width / scale));
    const sh = Math.min(vh - sy, Math.round(gRect.height / scale));

    if (sw < 100 || sh < 100) {
      return { sx: 0, sy: 0, sw: vw, sh: vh, vw, vh };
    }
    return { sx, sy, sw, sh, vw, vh };
  }

  function actualizarUIFeedback(estado, mensaje, progreso) {
    const guideEl = document.getElementById("utsc-camera-guide-box");
    const captionEl = document.getElementById("utsc-camera-caption");
    const barEl = document.getElementById("utsc-cam-progress-bar");
    const ovalRing = guideEl ? guideEl.querySelector(".cam-oval-progress-ring") : null;

    if (captionEl && mensaje) {
      captionEl.textContent = mensaje;
      captionEl.classList.toggle("is-locked", estado === "locked");
      captionEl.classList.toggle("is-warning", estado === "warning");
    }

    if (guideEl) {
      guideEl.classList.toggle("is-locked", estado === "locked");
      guideEl.classList.toggle("is-warning", estado === "warning");
    }

    const pct = Math.max(0, Math.min(1, progreso || 0));
    if (barEl) {
      barEl.style.width = `${Math.round(pct * 100)}%`;
    }
    if (ovalRing) {
      const totalLen = 1055;
      ovalRing.style.strokeDashoffset = String(Math.round(totalLen * (1 - pct)));
    }
  }

  function analizarFrameActual(videoEl, guideEl) {
    if (!analysisCanvas) {
      analysisCanvas = document.createElement("canvas");
      analysisCtx = analysisCanvas.getContext("2d", { willReadFrequently: true });
    }

    const coords = calcularCoordenadasGuia(videoEl, guideEl);
    const w = 160;
    const h = Math.max(96, Math.round((coords.sh / Math.max(1, coords.sw)) * w));
    if (analysisCanvas.width !== w || analysisCanvas.height !== h) {
      analysisCanvas.width = w;
      analysisCanvas.height = h;
      prevSampleGray = null;
    }

    analysisCtx.drawImage(videoEl, coords.sx, coords.sy, coords.sw, coords.sh, 0, 0, w, h);
    const imgData = analysisCtx.getImageData(0, 0, w, h).data;
    const total = w * h;
    const gray = new Float32Array(total);

    let sumLuma = 0;
    let skinCenterCount = 0;
    let centerPixels = 0;

    const cx0 = Math.floor(w * 0.22);
    const cx1 = Math.floor(w * 0.78);
    const cy0 = Math.floor(h * 0.18);
    const cy1 = Math.floor(h * 0.82);

    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const idx = y * w + x;
        const p = idx * 4;
        const r = imgData[p];
        const g = imgData[p + 1];
        const b = imgData[p + 2];
        const luma = 0.299 * r + 0.587 * g + 0.114 * b;
        gray[idx] = luma;
        sumLuma += luma;

        if (x >= cx0 && x <= cx1 && y >= cy0 && y <= cy1) {
          centerPixels++;
          const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
          const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
          if (cb >= 77 && cb <= 129 && cr >= 132 && cr <= 176 && luma > 45) {
            skinCenterCount++;
          }
        }
      }
    }

    const meanLuma = sumLuma / total;

    // Nitidez Laplaciana + densidad de bordes internos
    let lapSum = 0;
    let edgeHits = 0;
    let innerSamples = 0;
    for (let y = 2; y < h - 2; y++) {
      for (let x = 2; x < w - 2; x++) {
        const idx = y * w + x;
        const lap = Math.abs(
          4 * gray[idx] - gray[idx - 1] - gray[idx + 1] - gray[idx - w] - gray[idx + w]
        );
        lapSum += lap;
        innerSamples++;
        if (lap > 18) edgeHits++;
      }
    }
    const sharpness = lapSum / Math.max(1, innerSamples);
    const edgeRatio = edgeHits / Math.max(1, innerSamples);

    // Estabilidad respecto al frame anterior
    let motionDelta = 99;
    if (prevSampleGray && prevSampleGray.length === gray.length) {
      let diffSum = 0;
      for (let i = 0; i < total; i++) {
        diffSum += Math.abs(gray[i] - prevSampleGray[i]);
      }
      motionDelta = diffSum / total;
    }
    prevSampleGray = gray;

    return {
      meanLuma,
      sharpness,
      edgeRatio,
      motionDelta,
      skinRatio: skinCenterCount / Math.max(1, centerPixels),
      coords
    };
  }

  async function evaluarCicloAutoCaptura() {
    if (autoCaptureTriggered || !activeStream) return;
    const videoEl = document.getElementById("utsc-camera-video");
    const guideEl = document.getElementById("utsc-camera-guide-box");
    if (!videoEl || !guideEl || videoEl.readyState < 2 || videoEl.videoWidth <= 0) {
      return;
    }

    const stats = analizarFrameActual(videoEl, guideEl);
    const esSelfie = currentTargetDocType === "SELFIE_BIOMETRICA";

    let listo = false;
    let mensaje = LEYENDAS_GUIA[currentTargetDocType] || "Alinea dentro del marco";
    let estado = "searching";

    if (stats.meanLuma < 45) {
      estado = "warning";
      mensaje = "Poca luz, busca un lugar mas iluminado";
      stabilityScore = Math.max(0, stabilityScore - 2);
    } else if (stats.meanLuma > 238) {
      estado = "warning";
      mensaje = "Demasiado reflejo, evita luz directa";
      stabilityScore = Math.max(0, stabilityScore - 2);
    } else if (esSelfie) {
      let rostroOk = stats.skinRatio >= 0.20;
      if (nativeFaceDetector) {
        try {
          const faces = await nativeFaceDetector.detect(analysisCanvas);
          if (faces && faces.length === 1) {
            const box = faces[0].boundingBox;
            const cx = (box.x + box.width / 2) / analysisCanvas.width;
            const cy = (box.y + box.height / 2) / analysisCanvas.height;
            const relW = box.width / analysisCanvas.width;
            rostroOk = cx >= 0.28 && cx <= 0.72 && cy >= 0.25 && cy <= 0.75 && relW >= 0.28 && relW <= 0.88;
          } else if (faces && faces.length === 0) {
            rostroOk = false;
          }
        } catch (_) {
          // Usa respaldo YCbCr
        }
      }

      if (!rostroOk) {
        mensaje = "Centra tu rostro dentro del ovalo";
        stabilityScore = Math.max(0, stabilityScore - 2);
      } else if (stats.sharpness < 4.5) {
        estado = "warning";
        mensaje = "Limpia o enfoca la camara";
        stabilityScore = Math.max(0, stabilityScore - 1);
      } else if (stats.motionDelta > 7.5) {
        estado = "locked";
        mensaje = "No te muevas...";
        stabilityScore = Math.max(1, stabilityScore);
      } else {
        listo = true;
      }
    } else {
      // Documentos (INE, Acta, CURP, Comprobante)
      if (stats.edgeRatio < 0.055 || stats.sharpness < 5.5) {
        mensaje = LEYENDAS_GUIA[currentTargetDocType] || "Coloca el documento dentro del marco";
        stabilityScore = Math.max(0, stabilityScore - 2);
      } else if (stats.motionDelta > 7.0) {
        estado = "locked";
        mensaje = "No te muevas...";
        stabilityScore = Math.max(1, stabilityScore);
      } else {
        listo = true;
      }
    }

    const PASOS_ESTABILIDAD = 6; // ~1.0 segundo estable
    if (listo) {
      stabilityScore = Math.min(PASOS_ESTABILIDAD, stabilityScore + 1);
      estado = "locked";
      mensaje = stabilityScore >= PASOS_ESTABILIDAD ? "No te muevas... capturando" : "No te muevas...";
    }

    actualizarUIFeedback(estado, mensaje, stabilityScore / PASOS_ESTABILIDAD);

    if (stabilityScore >= PASOS_ESTABILIDAD && !autoCaptureTriggered) {
      autoCaptureTriggered = true;
      detenerAutoCaptura();
      setTimeout(() => {
        capturarFotogramaAltaResolucion();
      }, 140);
    }
  }

  function iniciarAutoCaptura() {
    detenerAutoCaptura();
    autoCaptureTriggered = false;
    prevSampleGray = null;
    stabilityScore = 0;
    autoLoopTimer = setInterval(() => {
      evaluarCicloAutoCaptura();
    }, 170);
  }

  function detenerAutoCaptura() {
    if (autoLoopTimer) {
      clearInterval(autoLoopTimer);
      autoLoopTimer = null;
    }
  }

  async function iniciarStreamCamara(facingMode) {
    detenerStreamCamara();
    const videoEl = document.getElementById("utsc-camera-video");
    if (!videoEl) return { ok: false, reason: "no_video_el" };

    videoEl.setAttribute("playsinline", "true");
    videoEl.setAttribute("autoplay", "true");
    videoEl.muted = true;
    videoEl.style.transform = facingMode === "user" ? "scaleX(-1)" : "none";

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      return {
        ok: false,
        reason: window.isSecureContext ? "unsupported" : "insecure_http"
      };
    }

    const esMovilVertical = window.innerHeight > window.innerWidth;
    const idealW = esMovilVertical && facingMode === "user" ? 1080 : 1920;
    const idealH = esMovilVertical && facingMode === "user" ? 1440 : 1080;

    const intentos = [
      {
        audio: false,
        video: {
          facingMode: { exact: facingMode },
          width: { ideal: idealW },
          height: { ideal: idealH }
        }
      },
      {
        audio: false,
        video: {
          facingMode: { ideal: facingMode }
        }
      },
      {
        audio: false,
        video: true
      }
    ];

    for (const constraints of intentos) {
      try {
        activeStream = await navigator.mediaDevices.getUserMedia(constraints);
        videoEl.srcObject = activeStream;
        await videoEl.play();
        iniciarAutoCaptura();
        return { ok: true };
      } catch (err) {
        if (err && (err.name === "NotAllowedError" || err.name === "PermissionDeniedError")) {
          return { ok: false, reason: "permission_denied" };
        }
      }
    }

    return { ok: false, reason: "device_error" };
  }

  function detenerStreamCamara() {
    detenerAutoCaptura();
    if (activeStream) {
      activeStream.getTracks().forEach((track) => track.stop());
      activeStream = null;
    }
    const videoEl = document.getElementById("utsc-camera-video");
    if (videoEl) {
      videoEl.srcObject = null;
    }
  }

  function mostrarAvisoEnVisor(titulo, mensajeHtml) {
    const svgLayer = document.getElementById("utsc-camera-svg-overlay");
    if (!svgLayer) return;
    svgLayer.innerHTML = `
      <div style="position:absolute; inset:0; background:rgba(15,23,42,0.92); display:flex; align-items:center; justify-content:center; padding:1.5rem; pointer-events:auto;">
        <div style="max-width:420px; background:#1E293B; border:1px solid #3B82F6; border-radius:16px; padding:1.5rem; text-align:center; color:#F8FAFC;">
          <div style="font-weight:700; font-size:1.05rem; margin-bottom:0.6rem; color:#93C5FD;">${titulo}</div>
          <div style="font-size:0.86rem; line-height:1.5; color:#CBD5E1; margin-bottom:1.15rem;">${mensajeHtml}</div>
        </div>
      </div>
    `;
  }

  async function abrirModalCamara(tipoDocumento, onCaptureBlobCallback) {
    currentTargetDocType = tipoDocumento;
    currentCallbackOnCapture = onCaptureBlobCallback;
    currentFacingMode = tipoDocumento === "SELFIE_BIOMETRICA" ? "user" : "environment";

    const modal = document.getElementById("utsc-camera-modal");
    const svgLayer = document.getElementById("utsc-camera-svg-overlay");
    const captionEl = document.getElementById("utsc-camera-caption");
    const titleEl = document.getElementById("utsc-camera-title");

    if (!modal) return;

    if (svgLayer) {
      svgLayer.innerHTML = obtenerSvgOverlayPorTipo(tipoDocumento);
    }
    if (captionEl) {
      captionEl.classList.remove("is-locked", "is-warning");
      captionEl.textContent = LEYENDAS_GUIA[tipoDocumento] || "Alinea el documento dentro del marco";
    }
    if (titleEl) {
      titleEl.textContent = `Captura en Vivo — ${tipoDocumento.replace(/_/g, " ")}`;
    }

    modal.classList.add("open");
    const res = await iniciarStreamCamara(currentFacingMode);
    if (!res.ok) {
      if (res.reason === "insecure_http") {
        const httpsUrl = `https://${window.location.hostname}:8443${window.location.pathname}${window.location.search}`;
        mostrarAvisoEnVisor(
          "Se requiere conexion segura HTTPS para camara en vivo",
          `Por seguridad de Android/iOS, la camara integrada en el navegador solo se activa en HTTPS.<br><br>
          <a href="${httpsUrl}" style="display:inline-block; background:#2563EB; color:#FFFFFF; padding:0.65rem 1.15rem; border-radius:10px; text-decoration:none; font-weight:700;">Abrir version segura HTTPS (:8443)</a>`
        );
      } else if (res.reason === "permission_denied") {
        mostrarAvisoEnVisor(
          "Permiso de camara bloqueado",
          "Permita el acceso a la camara en el icono del candado/configuracion de la barra de direcciones del navegador y vuelva a intentarlo."
        );
      } else {
        mostrarAvisoEnVisor(
          "No se pudo iniciar la camara en el navegador",
          "Verifique que su dispositivo tenga camara disponible o que no este siendo usada por otra aplicacion."
        );
      }
    }
  }

  function cerrarModalCamara() {
    detenerStreamCamara();
    const modal = document.getElementById("utsc-camera-modal");
    if (modal) {
      modal.classList.remove("open");
    }
  }

  async function alternarDispositivoCamara() {
    currentFacingMode = currentFacingMode === "environment" ? "user" : "environment";
    await iniciarStreamCamara(currentFacingMode);
  }

  function capturarFotogramaAltaResolucion() {
    const videoEl = document.getElementById("utsc-camera-video");
    const guideEl = document.getElementById("utsc-camera-guide-box");
    const flashEl = document.getElementById("utsc-camera-flash");
    if (!videoEl) return;

    detenerAutoCaptura();
    const { sx, sy, sw, sh } = calcularCoordenadasGuia(videoEl, guideEl);

    const canvas = document.createElement("canvas");
    canvas.width = sw;
    canvas.height = sh;

    const ctx = canvas.getContext("2d");
    if (currentFacingMode === "user") {
      ctx.save();
      ctx.translate(sw, 0);
      ctx.scale(-1, 1);
      ctx.drawImage(videoEl, sx, sy, sw, sh, 0, 0, sw, sh);
      ctx.restore();
    } else {
      ctx.drawImage(videoEl, sx, sy, sw, sh, 0, 0, sw, sh);
    }

    if (flashEl && typeof gsap !== "undefined") {
      gsap.fromTo(flashEl, { opacity: 0.9 }, { opacity: 0, duration: 0.35, ease: "power2.out" });
    }

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const nombreArchivo = `captura_${(currentTargetDocType || "doc").toLowerCase()}_${Date.now()}.jpg`;
        const fileObj = new File([blob], nombreArchivo, { type: "image/jpeg" });
        const callback = currentCallbackOnCapture;
        const docType = currentTargetDocType;
        cerrarModalCamara();
        if (typeof callback === "function") {
          callback(fileObj, docType);
        }
      },
      "image/jpeg",
      0.95
    );
  }

  window.UTSCCameraKYC = {
    abrirModalCamara,
    cerrarModalCamara,
    alternarDispositivoCamara,
    capturarFotogramaAltaResolucion
  };
})();
