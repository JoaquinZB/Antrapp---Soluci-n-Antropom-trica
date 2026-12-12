(function () {
  const raiz = document.getElementById('seguimiento');
  const fuente = document.getElementById('datos-seguimiento');
  if (!raiz || !fuente) return;

  const { controles, grupos, textos } = JSON.parse(fuente.textContent);
  const metricas = new Map();
  grupos.forEach((g) => g.metricas.forEach((m) => metricas.set(m.clave, m)));

  const selDesde = document.getElementById('seg-desde');
  const selHasta = document.getElementById('seg-hasta');
  const cuerpo = document.getElementById('seg-tabla');
  const aviso = document.getElementById('seg-aviso');
  const cambiosTexto = document.getElementById('seg-textos');
  const lienzo = document.getElementById('seg-grafico');
  const tooltip = document.getElementById('seg-tooltip');
  const ultimo = controles.length - 1;
  let activa = metricas.has('peso_kg') ? 'peso_kg' : metricas.keys().next().value;

  function nodo(etiqueta, clase, texto) {
    const el = document.createElement(etiqueta);
    if (clase) el.className = clase;
    if (texto !== undefined) el.textContent = texto;
    return el;
  }

  function svg(etiqueta, atributos, texto) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', etiqueta);
    Object.entries(atributos).forEach(([k, v]) => el.setAttribute(k, v));
    if (texto !== undefined) el.textContent = texto;
    return el;
  }

  const formato = (m, v) => (v === null ? '—' : v.toFixed(m.decimales));
  const conUnidad = (m, v) => `${formato(m, v)}${v !== null && m.unidad ? ` ${m.unidad}` : ''}`;

  // ---------- Comparación entre dos controles ----------
  function cambio(m, antes, ahora) {
    if (antes === null || ahora === null) return { texto: '—', detalle: '' };
    const dif = Number((ahora - antes).toFixed(m.decimales));
    if (dif === 0) return { texto: 'Sin cambio', detalle: '' };
    const signo = dif > 0 ? '+' : '−';
    const porcentaje = (Math.abs(ahora - antes) / antes) * 100;
    return {
      texto: `${dif > 0 ? '▲' : '▼'} ${signo}${Math.abs(dif).toFixed(m.decimales)}`,
      // En una medida que ya es porcentaje, el cambio relativo solo confunde.
      detalle: m.unidad === '%' ? 'puntos' : `${signo}${porcentaje.toFixed(1)} %`,
    };
  }

  function pintarComparacion() {
    const a = Number(selDesde.value);
    const b = Number(selHasta.value);
    document.getElementById('seg-col-desde').textContent = controles[a].etiqueta;
    document.getElementById('seg-col-hasta').textContent = controles[b].etiqueta;

    cuerpo.replaceChildren();
    grupos.forEach((g) => {
      const filas = g.metricas.filter((m) => m.valores[a] !== null || m.valores[b] !== null);
      if (!filas.length) return;
      const titulo = nodo('tr', 'seg-grupo');
      const celda = nodo('th', '', g.nombre);
      celda.colSpan = 4;
      celda.scope = 'colgroup';
      titulo.append(celda);
      cuerpo.append(titulo);

      filas.forEach((m) => {
        const fila = nodo('tr', 'seg-fila');
        fila.dataset.clave = m.clave;
        const nombre = nodo('td');
        const boton = nodo('button', 'seg-metrica', m.nombre);
        boton.type = 'button';
        boton.title = 'Ver en el gráfico';
        if (m.unidad) boton.append(nodo('small', '', ` ${m.unidad}`));
        nombre.append(boton);
        const { texto, detalle } = cambio(m, m.valores[a], m.valores[b]);
        const delta = nodo('td', 'derecha');
        delta.append(nodo('strong', texto.includes(' ') && texto !== 'Sin cambio' ? '' : 'igual', texto));
        if (detalle) delta.append(nodo('small', 'seg-detalle', detalle));
        fila.append(nombre, nodo('td', 'derecha', formato(m, m.valores[a])), nodo('td', 'derecha', formato(m, m.valores[b])), delta);
        fila.addEventListener('click', () => elegir(m.clave));
        cuerpo.append(fila);
      });
    });

    const [ea, eb] = [controles[a].ecuacion, controles[b].ecuacion];
    aviso.hidden = !(ea && eb && ea !== eb);
    aviso.textContent = `La grasa corporal se calculó con ecuaciones distintas (${ea} y ${eb}): parte de la diferencia puede deberse al método y no a un cambio real.`;

    cambiosTexto.replaceChildren();
    const distintos = textos.filter((t) => t.valores[a] !== t.valores[b]);
    if (!distintos.length) {
      cambiosTexto.append(nodo('p', 'ayuda', 'Sin cambios en la anamnesis, objetivos ni observaciones entre estos controles.'));
    }
    distintos.forEach((t) => {
      const item = nodo('div', 'seg-texto');
      item.append(
        nodo('strong', '', t.nombre),
        nodo('span', 'seg-antes', t.valores[a] || 'Sin registro'),
        nodo('span', 'seg-flecha', '→'),
        nodo('span', 'seg-ahora', t.valores[b] || 'Sin registro')
      );
      cambiosTexto.append(item);
    });
    marcarActiva();
  }

  function marcarActiva() {
    const pareja = metricas.get(activa).pareja;
    cuerpo.querySelectorAll('.seg-fila').forEach((fila) => {
      const sel = fila.dataset.clave === activa || fila.dataset.clave === pareja;
      fila.classList.toggle('activa', sel);
      fila.querySelector('button').setAttribute('aria-pressed', String(sel));
    });
  }

  function elegir(clave) {
    activa = clave;
    marcarActiva();
    dibujar();
  }

  // ---------- Gráfico ----------
  function marcasEje(min, max) {
    const bruto = (max - min) / 3 || 1;
    const base = 10 ** Math.floor(Math.log10(bruto));
    const paso = [1, 2, 5, 10].map((f) => f * base).find((p) => p >= bruto);
    const marcas = [];
    for (let i = Math.floor(min / paso); ; i += 1) {
      marcas.push(i * paso);
      if (i * paso >= max) break;
    }
    return { marcas, decimales: Math.max(0, -Math.floor(Math.log10(paso) + 1e-9)) };
  }

  function dibujar() {
    const m = metricas.get(activa);
    const otra = m.pareja && metricas.get(m.pareja);
    // Izquierdo siempre va con el primer color y derecho con el segundo.
    const series = (otra ? [m, otra] : [m]).sort((x) => (x.lado === 'Derecho' ? 1 : -1));
    const titulo = m.titulo || m.nombre;
    document.getElementById('seg-titulo').textContent = m.unidad ? `${titulo} (${m.unidad})` : titulo;

    const leyenda = document.getElementById('seg-leyenda');
    leyenda.replaceChildren();
    if (series.length > 1) {
      series.forEach((s, i) => {
        const item = nodo('span', 'seg-clave');
        item.append(nodo('i', `serie-${i + 1}`), document.createTextNode(s.lado));
        leyenda.append(item);
      });
    }

    tooltip.hidden = true;
    lienzo.replaceChildren();
    const ancho = Math.max(lienzo.clientWidth, 280);
    const alto = 230;
    const margen = { arriba: 18, derecha: 62, abajo: 28, izquierda: 50 };
    const valores = series.flatMap((s) => s.valores.filter((v) => v !== null));
    const eje = marcasEje(Math.min(...valores), Math.max(...valores));
    const [yMin, yMax] = [eje.marcas[0], eje.marcas[eje.marcas.length - 1]];
    const tiempos = controles.map((c) => new Date(c.fecha).getTime());
    const rango = tiempos[ultimo] - tiempos[0];
    const anchoUtil = ancho - margen.izquierda - margen.derecha;
    const x = (i) => margen.izquierda + (rango ? (tiempos[i] - tiempos[0]) / rango : i / ultimo) * anchoUtil;
    const y = (v) => alto - margen.abajo - ((v - yMin) / (yMax - yMin || 1)) * (alto - margen.arriba - margen.abajo);

    const grafico = svg('svg', {
      viewBox: `0 0 ${ancho} ${alto}`, width: ancho, height: alto, role: 'img', tabindex: 0,
      'aria-label': `Evolución de ${titulo}. Los valores están en la tabla de comparación.`,
    });
    eje.marcas.forEach((v) => {
      grafico.append(
        svg('line', { class: 'seg-rejilla', x1: margen.izquierda, x2: ancho - margen.derecha, y1: y(v), y2: y(v) }),
        svg('text', { class: 'seg-eje', x: margen.izquierda - 8, y: y(v) + 4, 'text-anchor': 'end' }, v.toFixed(eje.decimales))
      );
    });

    // Fechas: siempre la primera y la última; las intermedias solo si caben.
    let libre = -Infinity;
    controles.forEach((c, i) => {
      const cabe = x(i) - libre >= 84 && (i === ultimo || x(ultimo) - x(i) >= 84);
      if (i !== 0 && i !== ultimo && !cabe) return;
      if (i === ultimo && x(i) - libre < 40) return;
      libre = x(i);
      grafico.append(svg('text', { class: 'seg-eje', x: x(i), y: alto - 8, 'text-anchor': 'middle' }, c.etiqueta));
    });

    const guia = svg('line', { class: 'seg-guia', y1: margen.arriba, y2: alto - margen.abajo, visibility: 'hidden' });
    grafico.append(guia);

    const finales = [];
    series.forEach((s, n) => {
      const puntos = s.valores.map((v, i) => (v === null ? null : { i, v })).filter(Boolean);
      if (!puntos.length) return;
      grafico.append(svg('polyline', { class: `seg-linea serie-${n + 1}`, points: puntos.map((p) => `${x(p.i)},${y(p.v)}`).join(' ') }));
      puntos.forEach((p) => grafico.append(svg('circle', { class: `seg-punto serie-${n + 1}`, cx: x(p.i), cy: y(p.v), r: 4.5 })));
      const fin = puntos[puntos.length - 1];
      finales.push({ x: x(fin.i), y: y(fin.v), texto: formato(s, fin.v) });
    });
    // Si los dos valores finales se tocan, los muestran el tooltip y la tabla.
    if (finales.length < 2 || Math.abs(finales[0].y - finales[1].y) >= 15) {
      finales.forEach((f) => grafico.append(svg('text', { class: 'seg-valor', x: f.x + 11, y: f.y + 4 }, f.texto)));
    }

    let foco = ultimo;
    function mostrar(i) {
      foco = i;
      guia.setAttribute('x1', x(i));
      guia.setAttribute('x2', x(i));
      guia.setAttribute('visibility', 'visible');
      tooltip.replaceChildren(nodo('span', 'seg-tt-fecha', controles[i].etiqueta));
      series.forEach((s, n) => {
        const linea = nodo('span', 'seg-tt-fila');
        if (series.length > 1) linea.append(nodo('i', `serie-${n + 1}`));
        linea.append(nodo('strong', '', conUnidad(s, s.valores[i])));
        if (series.length > 1) linea.append(nodo('span', '', s.lado));
        tooltip.append(linea);
      });
      tooltip.hidden = false;
      const izquierda = x(i) + 14 + tooltip.offsetWidth > ancho ? x(i) - tooltip.offsetWidth - 14 : x(i) + 14;
      tooltip.style.left = `${izquierda}px`;
    }
    function ocultar() {
      guia.setAttribute('visibility', 'hidden');
      tooltip.hidden = true;
    }
    grafico.addEventListener('pointermove', (ev) => {
      const px = ev.clientX - grafico.getBoundingClientRect().left;
      let cerca = 0;
      controles.forEach((_, i) => {
        if (Math.abs(x(i) - px) < Math.abs(x(cerca) - px)) cerca = i;
      });
      mostrar(cerca);
    });
    grafico.addEventListener('pointerleave', ocultar);
    grafico.addEventListener('focus', () => mostrar(foco));
    grafico.addEventListener('blur', ocultar);
    grafico.addEventListener('keydown', (ev) => {
      const paso = { ArrowLeft: -1, ArrowRight: 1 }[ev.key];
      if (!paso) return;
      ev.preventDefault();
      mostrar(Math.min(Math.max(foco + paso, 0), ultimo));
    });
    lienzo.append(grafico);
  }

  // ---------- Controles ----------
  controles.forEach((c, i) => {
    [selDesde, selHasta].forEach((sel) => {
      sel.append(new Option(`${c.etiqueta} · control ${i + 1}`, i));
    });
  });

  function comparar(a, b) {
    selDesde.value = a;
    selHasta.value = b;
    pintarComparacion();
  }
  [selDesde, selHasta].forEach((sel) => sel.addEventListener('change', pintarComparacion));
  document.getElementById('seg-anterior').addEventListener('click', () => comparar(ultimo - 1, ultimo));
  document.getElementById('seg-inicio').addEventListener('click', () => comparar(0, ultimo));

  let anchoPrevio = 0;
  new ResizeObserver(() => {
    if (lienzo.clientWidth !== anchoPrevio) {
      anchoPrevio = lienzo.clientWidth;
      dibujar();
    }
  }).observe(lienzo);

  comparar(ultimo - 1, ultimo);
})();
