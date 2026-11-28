/* ==========================================================================
   SISTEMA DE CAPTURA DUAL Y MARCOS GUIA SVG TIPO BANCA DIGITAL (camera-kyc.js)
   - Selector dual Archivo / Camara en vivo para todos los documentos
   - WebRTC navigator.mediaDevices.getUserMedia con soporte de cambio de camara
   - Overlays vectoriales SVG especificos por tipo de documento (Layout Fantasma):
     * INE_ANVERSO (1.586:1 con silueta de retrato, encabezado e items)
     * INE_REVERSO (1.586:1 con firma/huella, QR y 3 lineas MRZ)
     * ACTA_NACIMIENTO, CURP, COMPROBANTE_DOMICILIO (Carta vertical 1:1.35)
     * SELFIE_BIOMETRICA (Ovalo facial centrado con reticula ocular)
   - Captura en Canvas oculto a JPEG 95% y envio directo via Fetch API
   ========================================================================== */

(function () {
  "use strict";

  let activeStream = null;
  let currentFacingMode = "environment";
  let currentTargetDocType = null;
  let currentCallbackOnCapture = null;

  const LEYENDAS_GUIA = {
    INE_ANVERSO: "Alinea el frente de tu INE dentro del marco",
    INE_REVERSO: "Alinea el reverso de tu INE dentro del marco",
    ACTA_NACIMIENTO: "Encuadra el Acta de Nacimiento completa y nitida",
    CURP: "Alinea tu constancia CURP dentro de las esquinas guia",
    COMPROBANTE_DOMICILIO: "Encuadra el recibo de servicio domestico legible",
    SELFIE_BIOMETRICA: "Ubica tu rostro en el ovalo central con buena iluminacion"
  };

  /**
   * Genera el marco guia proporcional (aspect-ratio exacto en PC y Movil sin recortes)
   * con mascara perimetral por box-shadow y layout fantasma interno SVG.
   */
  function obtenerSvgOverlayPorTipo(tipoDocumento) {
    if (tipoDocumento === "INE_ANVERSO") {
      return `
        <div id="utsc-camera-guide-box" style="position:relative; width:min(92%, 560px); aspect-ratio:1.586 / 1; border-radius:16px; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.76);">
          <svg viewBox="0 0 580 366" width="100%" height="100%" style="display:block;">
            <rect x="2" y="2" width="576" height="362" rx="16" fill="none" stroke="#3B82F6" stroke-width="2.5" stroke-dasharray="12 6"/>
            <path d="M2 38 V2 H38 M542 2 H578 V38 M578 328 V364 H542 M38 364 H2 V328" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>
            <g opacity="0.48" stroke="#FFFFFF" fill="none" stroke-width="1.5">
              <circle cx="62" cy="40" r="21" stroke="#93C5FD"/>
              <rect x="96" y="18" width="460" height="42" rx="6"/>
              <text x="326" y="37" text-anchor="middle" fill="#FFFFFF" font-size="12" font-family="monospace" stroke="none">MEXICO · INSTITUTO NACIONAL ELECTORAL</text>
              <text x="326" y="52" text-anchor="middle" fill="#BFDBFE" font-size="10" font-family="monospace" stroke="none">CREDENCIAL PARA VOTAR</text>
              <!-- Fotografia titular izquierda + Firma inferior -->
              <rect x="32" y="86" width="136" height="186" rx="8" stroke="#3B82F6" stroke-width="2"/>
              <circle cx="100" cy="146" r="28"/>
              <path d="M52 256 C52 214, 148 214, 148 256"/>
              <rect x="38" y="286" width="124" height="32" rx="4" stroke-dasharray="4 3"/>
              <text x="100" y="306" text-anchor="middle" fill="#BFDBFE" font-size="9" font-family="monospace" stroke="none">FIRMA</text>
              <!-- Foto fantasma microtexto derecha -->
              <text x="518" y="92" text-anchor="middle" fill="#BFDBFE" font-size="9" font-family="monospace" stroke="none">SEXO</text>
              <rect x="478" y="106" width="76" height="102" rx="6" stroke-dasharray="3 3"/>
              <circle cx="516" cy="142" r="15"/>
              <path d="M488 198 C488 175, 544 175, 544 198"/>
              <!-- Bloques centrales: NOMBRE, DOMICILIO, CLAVE ELECTOR, CURP, VIGENCIA -->
              <text x="186" y="96" fill="#93C5FD" font-size="9" font-family="monospace" stroke="none">NOMBRE (PATERNO / MATERNO / NOMBRE)</text>
              <line x1="186" y1="110" x2="385" y2="110"/>
              <line x1="186" y1="126" x2="405" y2="126"/>
              <line x1="186" y1="142" x2="370" y2="142"/>
              <text x="186" y="170" fill="#93C5FD" font-size="9" font-family="monospace" stroke="none">DOMICILIO (CALLE / COLONIA / MUNICIPIO)</text>
              <line x1="186" y1="184" x2="435" y2="184"/>
              <line x1="186" y1="200" x2="455" y2="200"/>
              <line x1="186" y1="216" x2="400" y2="216"/>
              <rect x="186" y="234" width="368" height="22" rx="4" stroke="#3B82F6"/>
              <text x="194" y="249" fill="#BFDBFE" font-size="9.5" font-family="monospace" stroke="none">CLAVE DE ELECTOR · ANO DE REGISTRO</text>
              <rect x="186" y="266" width="368" height="54" rx="4" stroke="#3B82F6"/>
              <text x="194" y="286" fill="#FFFFFF" font-size="9.5" font-family="monospace" stroke="none">CURP (18 CARACTERES)</text>
              <text x="194" y="308" fill="#93C5FD" font-size="9.5" font-family="monospace" stroke="none">FECHA NACIMIENTO · SECCION · VIGENCIA</text>
            </g>
          </svg>
        </div>
      `;
    }

    if (tipoDocumento === "INE_REVERSO") {
      return `
        <div id="utsc-camera-guide-box" style="position:relative; width:min(92%, 560px); aspect-ratio:1.586 / 1; border-radius:16px; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.76);">
          <svg viewBox="0 0 580 366" width="100%" height="100%" style="display:block;">
            <rect x="2" y="2" width="576" height="362" rx="16" fill="none" stroke="#3B82F6" stroke-width="2.5" stroke-dasharray="12 6"/>
            <path d="M2 38 V2 H38 M542 2 H578 V38 M578 328 V364 H542 M38 364 H2 V328" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>
            <g opacity="0.48" stroke="#FFFFFF" fill="none" stroke-width="1.5">
              <rect x="24" y="18" width="125" height="28" rx="3"/>
              <text x="86" y="36" text-anchor="middle" fill="#BFDBFE" font-size="9" font-family="monospace" stroke="none">CODIGO BARRAS</text>
              <rect x="484" y="18" width="72" height="28" rx="4"/>
              <text x="520" y="36" text-anchor="middle" fill="#FFFFFF" font-size="11" font-family="monospace" stroke="none">INE</text>
              <rect x="24" y="62" width="182" height="182" rx="6" stroke="#3B82F6" stroke-width="2"/>
              <text x="115" y="156" text-anchor="middle" fill="#BFDBFE" font-size="11" font-family="monospace" stroke="none">QR 1</text>
              <rect x="218" y="62" width="182" height="182" rx="6" stroke="#3B82F6" stroke-width="2"/>
              <text x="309" y="156" text-anchor="middle" fill="#BFDBFE" font-size="11" font-family="monospace" stroke="none">QR 2</text>
              <rect x="414" y="82" width="44" height="58" rx="4"/>
              <rect x="468" y="62" width="88" height="88" rx="6" stroke="#3B82F6"/>
              <text x="512" y="110" text-anchor="middle" fill="#BFDBFE" font-size="10" font-family="monospace" stroke="none">QR 3</text>
              <rect x="418" y="166" width="138" height="75" rx="4" stroke-dasharray="4 3"/>
              <text x="487" y="206" text-anchor="middle" fill="#BFDBFE" font-size="8.5" font-family="monospace" stroke="none">FIRMA</text>
              <rect x="24" y="262" width="532" height="82" rx="6" stroke="#3B82F6"/>
              <text x="290" y="284" text-anchor="middle" fill="#FFFFFF" font-size="10.5" font-family="monospace" stroke="none">IDMEX1382528441&lt;&lt;3904033366874</text>
              <text x="290" y="306" text-anchor="middle" fill="#BFDBFE" font-size="10.5" font-family="monospace" stroke="none">701204M3512311MEX&lt;&lt;01&lt;&lt;12345&lt;1</text>
              <text x="290" y="328" text-anchor="middle" fill="#BFDBFE" font-size="10.5" font-family="monospace" stroke="none">APELLIDO1&lt;APELLIDO2&lt;&lt;NOMBRE&lt;&lt;&lt;&lt;</text>
            </g>
          </svg>
        </div>
      `;
    }

    if (tipoDocumento === "SELFIE_BIOMETRICA") {
      return `
        <div id="utsc-camera-guide-box" style="position:relative; width:min(74%, 300px); aspect-ratio:1 / 1.28; border-radius:50%; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.78); border:3px dashed #3B82F6;">
          <svg viewBox="0 0 300 384" width="100%" height="100%" style="display:block;">
            <g opacity="0.42" stroke="#FFFFFF" stroke-width="1.4" fill="none">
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
      <div id="utsc-camera-guide-box" style="position:relative; width:min(82%, 340px); max-height:78%; aspect-ratio:1 / 1.35; border-radius:12px; box-shadow:0 0 0 9999px rgba(15, 23, 42, 0.76);">
        <svg viewBox="0 0 330 444" width="100%" height="100%" style="display:block;">
          <rect x="2" y="2" width="326" height="440" rx="10" fill="none" stroke="#3B82F6" stroke-width="2.5" stroke-dasharray="10 5"/>
          <path d="M2 34 V2 H34 M296 2 H328 V34 M328 410 V442 H296 M34 442 H2 V410" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>
          <g opacity="0.42" stroke="#FFFFFF" fill="none" stroke-width="1.5">
            <rect x="24" y="24" width="282" height="42" rx="6"/>
            <rect x="24" y="84" width="282" height="235" rx="6"/>
            <line x1="42" y1="118" x2="288" y2="118"/>
            <line x1="42" y1="152" x2="288" y2="152"/>
            <line x1="42" y1="186" x2="288" y2="186"/>
            <line x1="42" y1="220" x2="288" y2="220"/>
            <line x1="42" y1="254" x2="245" y2="254"/>
            <rect x="24" y="338" width="75" height="75" rx="6" stroke="#3B82F6"/>
            <rect x="116" y="355" width="190" height="40" rx="4"/>
          </g>
        </svg>
      </div>
    `;
  }

  async function iniciarStreamCamara(facingMode) {
    detenerStreamCamara();
    const videoEl = document.getElementById("utsc-camera-video");
    if (!videoEl) return { ok: false, reason: "no_video_el" };

    videoEl.setAttribute("playsinline", "true");
    videoEl.setAttribute("autoplay", "true");
    videoEl.muted = true;

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      return {
        ok: false,
        reason: window.isSecureContext ? "unsupported" : "insecure_http"
      };
    }

    const intentos = [
      {
        audio: false,
        video: {
          facingMode: { exact: facingMode },
          width: { ideal: 1920 },
          height: { ideal: 1080 }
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

  /**
   * Abre el visor modal de camara con el overlay vectorial SVG correspondiente
   */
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

  /**
   * Captura el fotograma exacto del video recortado al marco guia visible (object-fit: cover),
   * ejecuta destello de obturador y entrega el Blob JPEG 95% al callback de Fetch API.
   */
  function capturarFotogramaAltaResolucion() {
    const videoEl = document.getElementById("utsc-camera-video");
    const guideEl = document.getElementById("utsc-camera-guide-box");
    const flashEl = document.getElementById("utsc-camera-flash");
    if (!videoEl) return;

    const vw = videoEl.videoWidth || 1280;
    const vh = videoEl.videoHeight || 720;

    let sx = 0;
    let sy = 0;
    let sw = vw;
    let sh = vh;

    // Mapear las coordenadas visuales del marco guia sobre el video con object-fit: cover
    if (guideEl && videoEl.clientWidth > 0 && videoEl.clientHeight > 0) {
      const vRect = videoEl.getBoundingClientRect();
      const gRect = guideEl.getBoundingClientRect();
      const scale = Math.max(vRect.width / vw, vRect.height / vh);
      const renderedW = vw * scale;
      const renderedH = vh * scale;
      const offsetX = (renderedW - vRect.width) / 2;
      const offsetY = (renderedH - vRect.height) / 2;

      const relLeft = (gRect.left - vRect.left) + offsetX;
      const relTop = (gRect.top - vRect.top) + offsetY;

      sx = Math.max(0, Math.round(relLeft / scale));
      sy = Math.max(0, Math.round(relTop / scale));
      sw = Math.min(vw - sx, Math.round(gRect.width / scale));
      sh = Math.min(vh - sy, Math.round(gRect.height / scale));

      if (sw < 100 || sh < 100) {
        sx = 0; sy = 0; sw = vw; sh = vh;
      }
    }

    const canvas = document.createElement("canvas");
    canvas.width = sw;
    canvas.height = sh;

    const ctx = canvas.getContext("2d");
    ctx.drawImage(videoEl, sx, sy, sw, sh, 0, 0, sw, sh);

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
