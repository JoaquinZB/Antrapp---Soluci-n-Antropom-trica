const AntrApp = (() => {
  const CLAVE_TEMA = 'antrapp-tema';
  const PREFERENCIA_OSCURA = '(prefers-color-scheme: dark)';
  let temporizadorAviso = null;

  async function peticion(url, opciones = {}) {
    const respuesta = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...opciones,
    });
    let datos = {};
    try {
      datos = await respuesta.json();
    } catch {
      datos = {};
    }
    return { ok: respuesta.ok, estado: respuesta.status, datos };
  }

  function publicar(url, cuerpo) {
    return peticion(url, { method: 'POST', body: JSON.stringify(cuerpo) });
  }

  function avisar(mensaje, tipo = 'ok') {
    const elemento = document.getElementById('aviso');
    if (!elemento) return;
    elemento.textContent = mensaje;
    elemento.className = `aviso ${tipo}`;
    elemento.hidden = false;
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(() => {
      elemento.hidden = true;
    }, 3800);
  }

  function numero(valor, decimales = 1) {
    if (valor === null || valor === undefined || valor === '') return '—';
    const n = Number(valor);
    if (!Number.isFinite(n)) return '—';
    return n.toFixed(decimales);
  }

  function retrasar(fn, espera = 260) {
    let temporizador;
    return (...args) => {
      clearTimeout(temporizador);
      temporizador = setTimeout(() => fn(...args), espera);
    };
  }

  function temaGuardado() {
    try {
      return localStorage.getItem(CLAVE_TEMA) || 'sistema';
    } catch {
      return 'sistema';
    }
  }

  function temaEfectivo() {
    const explicito = document.documentElement.getAttribute('data-tema');
    if (explicito === 'claro' || explicito === 'oscuro') return explicito;
    return window.matchMedia(PREFERENCIA_OSCURA).matches ? 'oscuro' : 'claro';
  }

  function aplicarTema(valor) {
    if (valor === 'claro' || valor === 'oscuro') {
      document.documentElement.setAttribute('data-tema', valor);
    } else {
      document.documentElement.removeAttribute('data-tema');
    }

    document.querySelectorAll('[data-tema-opcion]').forEach((boton) => {
      const activo = boton.dataset.temaOpcion === valor;
      boton.classList.toggle('activo', activo);
      boton.setAttribute('aria-pressed', activo ? 'true' : 'false');
    });

    const texto = document.getElementById('texto-tema');
    if (texto) {
      const efectivo = temaEfectivo();
      texto.textContent = efectivo === 'oscuro' ? 'Tema oscuro' : 'Tema claro';
    }
  }

  function guardarTema(valor) {
    try {
      localStorage.setItem(CLAVE_TEMA, valor);
    } catch {
      return;
    }
    aplicarTema(valor);
  }

  function alternarTema() {
    guardarTema(temaEfectivo() === 'oscuro' ? 'claro' : 'oscuro');
  }

  function iniciarTema() {
    aplicarTema(temaGuardado());
    const boton = document.getElementById('boton-tema');
    if (boton) boton.addEventListener('click', alternarTema);
    document.querySelectorAll('[data-tema-opcion]').forEach((opcion) => {
      opcion.addEventListener('click', () => guardarTema(opcion.dataset.temaOpcion));
    });
    window.matchMedia(PREFERENCIA_OSCURA).addEventListener('change', () => {
      if (temaGuardado() === 'sistema') aplicarTema('sistema');
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', iniciarTema);
  } else {
    iniciarTema();
  }

  return { peticion, publicar, avisar, numero, retrasar, guardarTema, alternarTema };
})();
