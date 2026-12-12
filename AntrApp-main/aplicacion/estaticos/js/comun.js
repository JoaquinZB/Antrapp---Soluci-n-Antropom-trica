const AntrApp = (() => {
  const CLAVE_TEMA = 'antrapp-tema';
  const PREFERENCIA_OSCURA = '(prefers-color-scheme: dark)';
  let temporizadorAviso = null;

  async function peticion(url, opciones = {}) {
    let respuesta;
    try {
      respuesta = await fetch(url, {
        headers: { 'Content-Type': 'application/json' },
        ...opciones,
      });
    } catch {
      return { ok: false, estado: 0, datos: { detail: 'AntrApp no responde. Cierra el programa y ábrelo de nuevo.' } };
    }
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

  // FastAPI devuelve una lista en los errores de formato; solo se muestra texto legible.
  function detalle(respuesta, respaldo) {
    const texto = respuesta.datos && respuesta.datos.detail;
    return typeof texto === 'string' ? texto : respaldo;
  }

  async function abrirPdf(enlace) {
    if (enlace.dataset.ocupado) return;
    enlace.dataset.ocupado = '1';
    avisar('Generando PDF…', 'ok');
    const respuesta = await publicar(`${enlace.getAttribute('href')}/abrir`, {});
    delete enlace.dataset.ocupado;
    if (!respuesta.ok) {
      avisar(detalle(respuesta, 'No se pudo generar el PDF'), 'error');
      return;
    }
    const { aviso_pdf: aviso, pdf_abierto: abierto, ruta_pdf: ruta } = respuesta.datos;
    if (!abierto) avisar(`El PDF no se pudo abrir solo; está en ${ruta}`, 'error');
    else avisar(aviso || 'PDF abierto', 'ok');
  }

  document.addEventListener('click', (evento) => {
    const enlace = evento.target.closest('a[data-abrir-pdf]');
    if (!enlace) return;
    evento.preventDefault();
    abrirPdf(enlace);
  });

  function avisar(mensaje, tipo = 'ok') {
    const elemento = document.getElementById('aviso');
    if (!elemento) return;
    elemento.textContent = mensaje;
    elemento.className = `aviso ${tipo}`;
    elemento.hidden = false;
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(() => {
      elemento.hidden = true;
    }, Math.max(3800, mensaje.length * 70));
  }

  function plano(texto) {
    return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim().replace(/\s+/g, ' ');
  }

  // Lista de evaluados existentes bajo un campo de texto, mientras se escribe.
  function sugerir(entrada, { alElegir, detalle: describir, activo = () => true }) {
    const lista = document.createElement('div');
    lista.className = 'sugerencias';
    lista.id = `sugerencias-${entrada.id}`;
    lista.setAttribute('role', 'listbox');
    lista.hidden = true;
    entrada.parentElement.classList.add('con-sugerencias');
    entrada.after(lista);
    entrada.setAttribute('role', 'combobox');
    entrada.setAttribute('aria-autocomplete', 'list');
    entrada.setAttribute('aria-controls', lista.id);
    entrada.setAttribute('aria-expanded', 'false');
    let filas = [];
    let marcada = -1;
    let turno = 0;

    function cerrar() {
      turno += 1;
      lista.hidden = true;
      marcada = -1;
      entrada.setAttribute('aria-expanded', 'false');
      entrada.removeAttribute('aria-activedescendant');
    }

    function marcar(i) {
      marcada = i;
      Array.from(lista.children).forEach((el, n) => el.setAttribute('aria-selected', String(n === i)));
      entrada.setAttribute('aria-activedescendant', `${lista.id}-${i}`);
    }

    function elegir(i) {
      const fila = filas[i];
      cerrar();
      alElegir(fila);
    }

    const buscar = retrasar(async () => {
      const termino = entrada.value.trim();
      if (termino.length < 2 || !activo() || document.activeElement !== entrada) return;
      turno += 1;
      const mio = turno;
      const respuesta = await peticion(`/api/buscar?limite=6&busqueda=${encodeURIComponent(termino)}`);
      if (mio !== turno || !respuesta.ok) return;
      filas = respuesta.datos;
      marcada = -1;
      lista.replaceChildren(
        ...filas.map((f, i) => {
          const el = document.createElement('div');
          el.id = `${lista.id}-${i}`;
          el.setAttribute('role', 'option');
          el.setAttribute('aria-selected', 'false');
          const nombre = document.createElement('strong');
          nombre.textContent = f.nombre_completo;
          const datos = document.createElement('small');
          datos.textContent = `${f.rut_id} · ${describir(f)}`;
          el.append(nombre, datos);
          el.addEventListener('click', (ev) => {
            ev.preventDefault();
            elegir(i);
          });
          return el;
        })
      );
      lista.style.top = `${entrada.offsetTop + entrada.offsetHeight + 4}px`;
      lista.hidden = !filas.length;
      entrada.setAttribute('aria-expanded', String(filas.length > 0));
    }, 180);

    entrada.addEventListener('input', () => {
      cerrar();
      buscar();
    });
    entrada.addEventListener('blur', cerrar);
    lista.addEventListener('mousedown', (ev) => ev.preventDefault());
    entrada.addEventListener('keydown', (ev) => {
      if (lista.hidden) return;
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
        ev.preventDefault();
        const paso = ev.key === 'ArrowDown' ? 1 : -1;
        marcar((marcada + paso + filas.length) % filas.length);
      } else if (ev.key === 'Enter' && marcada >= 0) {
        ev.preventDefault();
        elegir(marcada);
      } else if (ev.key === 'Escape') {
        ev.preventDefault();
        cerrar();
      }
    });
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

  return { peticion, publicar, detalle, avisar, numero, plano, sugerir, retrasar, guardarTema, alternarTema };
})();
