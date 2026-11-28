/* ==========================================================================
   ORQUESTADOR DE MOTION DESIGN Y TELEMETRIA GSAP 3 (telemetry-ui.js)
   - Entrada escalonada de componentes
   - Escaner laser de telemetria en tiempo real durante Fetch API
   - Cascada de autocompletado "Zero-Typing Cascade" con destello esmeralda
   - Comparador interactivo Before/After (Cortina deslizante mouse + touch)
   - Medidor radial de integridad (0-100%) con stroke-dashoffset sincronizado
   ========================================================================== */

(function () {
  "use strict";

  const ESTADOS_TELEMETRIA = [
    "Procesando..."
  ];

  const intervalosTelemetria = new Map();

  /**
   * Animacion de entrada escalonada al cargar pantalla o cambiar de paso KYC.
   * Limpia la propiedad transform al terminar para no crear un containing block
   * que desplace elementos position: fixed (como la barra inferior en Android).
   */
  function animarEntradaComponentes(selector = ".gsap-reveal") {
    if (typeof gsap === "undefined") return;
    const elementos = document.querySelectorAll(selector);
    if (!elementos.length) return;
    gsap.fromTo(
      elementos,
      { y: 14, opacity: 0 },
      {
        y: 0,
        opacity: 1,
        duration: 0.48,
        stagger: 0.06,
        ease: "power3.out",
        clearProps: "transform"
      }
    );
  }

  /**
   * Activa el haz laser SVG de barrido vertical y rota estados reales de telemetria
   */
  function iniciarEscanerLaser(contenedorId) {
    const stage = document.getElementById(contenedorId);
    if (!stage) return;
    const overlay = stage.querySelector(".laser-scanner-overlay");
    if (!overlay) return;

    overlay.classList.add("active");
    const beam = overlay.querySelector(".laser-beam-line");
    const label = overlay.querySelector(".laser-telemetry-text");

    if (typeof gsap !== "undefined" && beam) {
      gsap.killTweensOf(beam);
      gsap.fromTo(
        beam,
        { top: "6%" },
        {
          top: "90%",
          duration: 1.35,
          repeat: -1,
          yoyo: true,
          ease: "sine.inOut"
        }
      );
    }

    let idx = 0;
    if (label) {
      label.textContent = ESTADOS_TELEMETRIA[0];
    }
    detenerIntervaloTelemetria(contenedorId);
    const timer = setInterval(() => {
      idx = (idx + 1) % ESTADOS_TELEMETRIA.length;
      if (label) {
        label.textContent = ESTADOS_TELEMETRIA[idx];
      }
    }, 1150);
    intervalosTelemetria.set(contenedorId, timer);
  }

  function detenerIntervaloTelemetria(contenedorId) {
    if (intervalosTelemetria.has(contenedorId)) {
      clearInterval(intervalosTelemetria.get(contenedorId));
      intervalosTelemetria.delete(contenedorId);
    }
  }

  function detenerEscanerLaser(contenedorId) {
    detenerIntervaloTelemetria(contenedorId);
    const stage = document.getElementById(contenedorId);
    if (!stage) return;
    const overlay = stage.querySelector(".laser-scanner-overlay");
    if (!overlay) return;
    const beam = overlay.querySelector(".laser-beam-line");
    if (typeof gsap !== "undefined" && beam) {
      gsap.killTweensOf(beam);
    }
    overlay.classList.remove("active");
  }

  /**
   * Cascada de Autocompletado ("Zero-Typing Cascade"):
   * Al recibir la respuesta de INE_ANVERSO, rellena cada campo del perfil
   * con gsap.fromTo escalonado (stagger: 0.08s), destello perimetral esmeralda
   * e icono SVG de check animado mediante stroke-dashoffset.
   */
  function ejecutarCascadaZeroTyping(datosExtraidos) {
    if (!datosExtraidos) return;

    const mapeoCampos = [
      { id: "zt-nombre-pila", valor: datosExtraidos.nombre || "" },
      { id: "zt-apellido-paterno", valor: datosExtraidos.apellido_paterno || "" },
      { id: "zt-apellido-materno", valor: datosExtraidos.apellido_materno || "" },
      { id: "zt-nombre", valor: datosExtraidos.nombre_completo || "" },
      { id: "zt-curp", valor: datosExtraidos.curp || "" },
      { id: "zt-fecha", valor: datosExtraidos.fecha_nacimiento || "" },
      { id: "zt-edad", valor: datosExtraidos.edad ? String(datosExtraidos.edad) : "" },
      { id: "zt-sexo", valor: datosExtraidos.sexo || "" },
      { id: "zt-calle-numero", valor: datosExtraidos.calle_numero || "" },
      { id: "zt-colonia", valor: datosExtraidos.colonia || "" },
      { id: "zt-codigo-postal", valor: datosExtraidos.codigo_postal || "" },
      { id: "zt-municipio", valor: datosExtraidos.municipio || "" },
      { id: "zt-domicilio", valor: datosExtraidos.domicilio || "" }
    ];

    const panelZeroTyping = document.getElementById("zero-typing-panel");
    if (panelZeroTyping) {
      panelZeroTyping.style.display = "block";
    }

    const inputs = [];
    mapeoCampos.forEach((item) => {
      const el = document.getElementById(item.id);
      if (el && item.valor) {
        el.value = item.valor;
        el.classList.add("zero-typing-flash");
        inputs.push(el);
        setTimeout(() => {
          el.classList.remove("zero-typing-flash");
        }, 2200);
      }
    });

    if (typeof gsap !== "undefined" && inputs.length) {
      gsap.fromTo(
        inputs,
        { scale: 0.98, y: 8, opacity: 0.3 },
        {
          scale: 1,
          y: 0,
          opacity: 1,
          duration: 0.45,
          stagger: 0.08,
          ease: "power3.out"
        }
      );

      const checksSvg = document.querySelectorAll(".zt-check-path");
      checksSvg.forEach((path) => {
        path.style.strokeDasharray = "24";
        path.style.strokeDashoffset = "24";
      });
      gsap.to(checksSvg, {
        strokeDashoffset: 0,
        duration: 0.5,
        stagger: 0.08,
        delay: 0.15,
        ease: "power2.out"
      });
    }
  }

  /**
   * Inicializa cualquier Comparador Interactivo Before/After (Cortina Deslizante)
   * soportando arrastre fluido con mouse y eventos touch.
   */
  function inicializarComparadoresBeforeAfter() {
    const comparadores = document.querySelectorAll(".ba-comparator");
    comparadores.forEach((comp) => {
      if (comp.dataset.initialized === "true") return;
      comp.dataset.initialized = "true";

      const beforeLayer = comp.querySelector(".ba-layer-before");
      const handle = comp.querySelector(".ba-handle");
      if (!beforeLayer || !handle) return;

      let arrastrando = false;

      const actualizarPosicion = (clientX) => {
        const rect = comp.getBoundingClientRect();
        let offsetX = clientX - rect.left;
        offsetX = Math.max(12, Math.min(rect.width - 12, offsetX));
        const pct = (offsetX / rect.width) * 100;
        const recorteDerecho = 100 - pct;
        beforeLayer.style.clipPath = `inset(0 ${recorteDerecho}% 0 0)`;
        handle.style.left = `${pct}%`;
      };

      comp.addEventListener("mousedown", (e) => {
        arrastrando = true;
        actualizarPosicion(e.clientX);
      });

      window.addEventListener("mousemove", (e) => {
        if (!arrastrando) return;
        actualizarPosicion(e.clientX);
      });

      window.addEventListener("mouseup", () => {
        arrastrando = false;
      });

      comp.addEventListener(
        "touchstart",
        (e) => {
          arrastrando = true;
          if (e.touches && e.touches[0]) {
            actualizarPosicion(e.touches[0].clientX);
          }
        },
        { passive: true }
      );

      comp.addEventListener(
        "touchmove",
        (e) => {
          if (!arrastrando) return;
          if (e.touches && e.touches[0]) {
            actualizarPosicion(e.touches[0].clientX);
          }
        },
        { passive: true }
      );

      comp.addEventListener("touchend", () => {
        arrastrando = false;
      });
    });
  }

  /**
   * Medidor Radial de Integridad (0-100%):
   * Dibuja progresivamente el anillo SVG y anima el contador numerico en JetBrains Mono.
   */
  function animarMedidorRadial(elementId, puntajeDestino) {
    const contenedor = document.getElementById(elementId);
    if (!contenedor) return;

    const circulo = contenedor.querySelector(".radial-gauge-value");
    const numeroTexto = contenedor.querySelector(".radial-gauge-number");
    if (!circulo || !numeroTexto) return;

    const radio = 70;
    const circunferencia = 2 * Math.PI * radio; // ~439.82
    circulo.style.strokeDasharray = `${circunferencia}`;

    const score = Math.max(0, Math.min(100, parseFloat(puntajeDestino) || 0));
    const offsetFinal = circunferencia - (score / 100) * circunferencia;

    // Color semantico del anillo en gama Azul
    if (score >= 90) {
      circulo.style.stroke = "#2563EB";
    } else if (score >= 70) {
      circulo.style.stroke = "#D97706";
    } else {
      circulo.style.stroke = "#DC2626";
    }

    if (typeof gsap !== "undefined") {
      gsap.to(circulo, {
        strokeDashoffset: offsetFinal,
        duration: 1.25,
        ease: "power3.out"
      });

      const objContador = { val: 0 };
      gsap.to(objContador, {
        val: score,
        duration: 1.25,
        ease: "power3.out",
        onUpdate: function () {
          numeroTexto.textContent = `${objContador.val.toFixed(1)}%`;
        }
      });
    } else {
      circulo.style.strokeDashoffset = `${offsetFinal}`;
      numeroTexto.textContent = `${score.toFixed(1)}%`;
    }
  }

  /**
   * Anima contadores KPI enteros en el Panel Administrativo Forense
   */
  function animarContadoresKPI() {
    const kpis = document.querySelectorAll("[data-kpi-count]");
    kpis.forEach((el) => {
      const target = parseInt(el.getAttribute("data-kpi-count") || "0", 10);
      if (typeof gsap !== "undefined") {
        const obj = { n: 0 };
        gsap.to(obj, {
          n: target,
          duration: 0.9,
          ease: "power2.out",
          onUpdate: () => {
            el.textContent = Math.round(obj.n).toString();
          }
        });
      } else {
        el.textContent = target.toString();
      }
    });
  }

  window.UTSCTelemetryUI = {
    animarEntradaComponentes,
    iniciarEscanerLaser,
    detenerEscanerLaser,
    ejecutarCascadaZeroTyping,
    inicializarComparadoresBeforeAfter,
    animarMedidorRadial,
    animarContadoresKPI
  };

  document.addEventListener("DOMContentLoaded", () => {
    animarEntradaComponentes();
    inicializarComparadoresBeforeAfter();
    animarContadoresKPI();
    const gauge = document.getElementById("utsc-radial-gauge");
    if (gauge && gauge.dataset.score) {
      animarMedidorRadial("utsc-radial-gauge", parseFloat(gauge.dataset.score));
    }
  });
})();
