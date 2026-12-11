(function () {
  const formulario = document.getElementById('formulario-evaluacion');
  if (!formulario) return;

  const CIRCUNFERENCIA = 2 * Math.PI * 68;
  let temporizador = null;
  let controladorPeticion = null;
  let ecuacionAnterior = '';
  let ultimoHashAlertas = '';
  let ultimoHashVitales = '';
  let ultimoHashZonas = '';
  let ultimoHashAdv = '';
  let ultimoHashRecs = '';
  let mostrarTodos = false;

  const SITIOS_POR_ECUACION = {
    faulkner: ['tricipital', 'subescapular', 'suprailiaco', 'abdominal'],
    durnin_womersley: ['biceps', 'tricipital', 'subescapular', 'suprailiaco'],
    slaughter: ['tricipital', 'pantorrilla'],
    yuhasz: ['tricipital', 'subescapular', 'suprailiaco', 'abdominal', 'muslo_medio', 'pantorrilla'],
    auto: ['tricipital', 'subescapular', 'suprailiaco', 'abdominal', 'biceps'],
  };

  const INFO_ECUACIONES = {
    faulkner: {
      poblacion: 'Adultos activos, fitness y deportistas',
      desc: 'Fórmula clásica de 4 pliegues. No depende de la edad ni de logaritmos; muy estable para controles periódicos.',
    },
    durnin_womersley: {
      poblacion: 'Población general adulta (17 a 72 años)',
      desc: 'Calcula densidad corporal ajustando coeficientes por sexo y rango de edad con ecuación de Siri.',
    },
    slaughter: {
      poblacion: 'Niños y adolescentes (6 a 17 años)',
      desc: 'Calibrada para población infanto-juvenil diferenciada por sexo.',
    },
    jackson_pollock_3: {
      poblacion: 'Adultos en entrenamiento y gimnasios (18 a 61 años)',
      desc: '3 pliegues diferenciados por sexo (H: pectoral, abdominal, muslo | M: tricipital, suprailíaco, muslo) + Siri.',
    },
    yuhasz: {
      poblacion: 'Deportistas y atletas de rendimiento (perfil ISAK)',
      desc: 'Integra 6 pliegues de tren superior e inferior para una lectura atlética completa.',
    },
    auto: {
      poblacion: 'Selección automática',
      desc: 'Aplica Durnin-Womersley si está el bíceps y la edad; en caso contrario usa Faulkner.',
    },
  };

  const campos = {
    evaluado_id: document.getElementById('evaluado_id'),
    nombre_completo: document.getElementById('nombre_completo'),
    rut_id: document.getElementById('rut_id'),
    fecha_nacimiento: document.getElementById('fecha_nacimiento'),
    fecha_evaluacion: document.getElementById('fecha_evaluacion'),
    sexo: document.getElementById('sexo'),
    peso_kg: document.getElementById('peso_kg'),
    estatura_cm: document.getElementById('estatura_cm'),
    perimetro_cintura_cm: document.getElementById('perimetro_cintura_cm'),
    perimetro_cadera_cm: document.getElementById('perimetro_cadera_cm'),
    perimetro_cuello_cm: document.getElementById('perimetro_cuello_cm'),
    perimetro_torax_cm: document.getElementById('perimetro_torax_cm'),
    perimetro_brazo_cm: document.getElementById('perimetro_brazo_cm'),
    perimetro_brazo_contraido_cm: document.getElementById('perimetro_brazo_contraido_cm'),
    perimetro_antebrazo_cm: document.getElementById('perimetro_antebrazo_cm'),
    perimetro_muslo_medio_cm: document.getElementById('perimetro_muslo_medio_cm'),
    perimetro_muslo_max_cm: document.getElementById('perimetro_muslo_max_cm'),
    perimetro_pantorrilla_cm: document.getElementById('perimetro_pantorrilla_cm'),
    nivel_actividad: document.getElementById('nivel_actividad'),
    fc_reposo: document.getElementById('fc_reposo'),
    pas_mmhg: document.getElementById('pas_mmhg'),
    pad_mmhg: document.getElementById('pad_mmhg'),
    ecuacion: document.getElementById('ecuacion'),
    observaciones: document.getElementById('observaciones'),
  };

  const panelVacio = document.getElementById('estado-vacio-resultados');
  const panelContenido = document.getElementById('contenido-resultados');
  const tarjetasPliegues = Array.from(document.querySelectorAll('.pliegue-card'));
  const inputsPliegues = Array.from(document.querySelectorAll('[data-pliegue]'));

  function sitiosRequeridos() {
    const eq = campos.ecuacion.value;
    const sexo = campos.sexo.value;
    if (eq === 'jackson_pollock_3') {
      return sexo === 'F'
        ? ['tricipital', 'suprailiaco', 'muslo_medio']
        : ['pectoral', 'abdominal', 'muslo_medio'];
    }
    return SITIOS_POR_ECUACION[eq] || SITIOS_POR_ECUACION.faulkner;
  }

  function actualizarVisibilidadPliegues(forzar = false) {
    const claveActual = `${campos.ecuacion.value}|${campos.sexo.value}|${mostrarTodos}`;
    if (!forzar && claveActual === ecuacionAnterior) return;
    ecuacionAnterior = claveActual;

    const reqs = new Set(sitiosRequeridos());
    const eq = campos.ecuacion.value;
    const info = INFO_ECUACIONES[eq];
    const cajaInfo = document.getElementById('info-ecuacion');
    if (cajaInfo && info) {
      cajaInfo.innerHTML = `
        <div class="info-eq-cabecera">
          <span class="pill-poblacion">${info.poblacion}</span>
          <span class="contador-req">${reqs.size} pliegues requeridos</span>
        </div>
        <p>${info.desc}</p>
      `;
    }

    tarjetasPliegues.forEach((item) => {
      const sitio = item.dataset.sitio;
      const esReq = reqs.has(sitio);
      const badge = item.querySelector(`[data-req="${sitio}"]`);
      if (badge && badge.hidden === esReq) badge.hidden = !esReq;
      item.classList.toggle('requerido', esReq);
      const debeOcultarse = !mostrarTodos && !esReq;
      if (item.hidden !== debeOcultarse) item.hidden = debeOcultarse;
    });

    const btn = document.getElementById('btn-alternar-pliegues');
    if (btn) {
      btn.textContent = mostrarTodos
        ? 'Mostrar solo pliegues de la ecuación'
        : 'Mostrar todos los pliegues (9 sitios)';
    }
  }

  function numero(campo) {
    if (!campo) return null;
    const valor = campo.value.trim();
    if (!valor) return null;
    const n = Number(valor);
    return Number.isFinite(n) ? n : null;
  }

  function entero(campo) {
    const n = numero(campo);
    return n !== null ? Math.round(n) : null;
  }

  function objetivosSeleccionados() {
    return Array.from(document.querySelectorAll('input[name="objetivos"]:checked')).map((el) => el.value);
  }

  function recolectar() {
    const pliegues = [];
    for (let i = 0; i < inputsPliegues.length; i++) {
      const entrada = inputsPliegues[i];
      const sitio = entrada.dataset.pliegue;
      const check = document.querySelector(`[data-check="${sitio}"]`);
      if (check && !check.checked) continue;
      const valor = numero(entrada);
      if (valor !== null) {
        pliegues.push({ sitio, valor_mm: valor });
      }
    }

    const idEvaluado = campos.evaluado_id.value ? Number(campos.evaluado_id.value) : null;
    return {
      evaluado_id: idEvaluado,
      nombre_completo: campos.nombre_completo.value.trim(),
      rut_id: campos.rut_id.value.trim(),
      fecha_nacimiento: campos.fecha_nacimiento.value || null,
      fecha_evaluacion: campos.fecha_evaluacion ? (campos.fecha_evaluacion.value || null) : null,
      sexo: campos.sexo.value,
      peso_kg: numero(campos.peso_kg),
      estatura_cm: numero(campos.estatura_cm),
      perimetro_cintura_cm: numero(campos.perimetro_cintura_cm),
      perimetro_cadera_cm: numero(campos.perimetro_cadera_cm),
      perimetro_cuello_cm: numero(campos.perimetro_cuello_cm),
      perimetro_torax_cm: numero(campos.perimetro_torax_cm),
      perimetro_brazo_cm: numero(campos.perimetro_brazo_cm),
      perimetro_brazo_contraido_cm: numero(campos.perimetro_brazo_contraido_cm),
      perimetro_antebrazo_cm: numero(campos.perimetro_antebrazo_cm),
      perimetro_muslo_medio_cm: numero(campos.perimetro_muslo_medio_cm),
      perimetro_muslo_max_cm: numero(campos.perimetro_muslo_max_cm),
      perimetro_pantorrilla_cm: numero(campos.perimetro_pantorrilla_cm),
      nivel_actividad: campos.nivel_actividad.value,
      fc_reposo: entero(campos.fc_reposo),
      pas_mmhg: entero(campos.pas_mmhg),
      pad_mmhg: entero(campos.pad_mmhg),
      objetivos: objetivosSeleccionados(),
      ecuacion: campos.ecuacion.value,
      observaciones: campos.observaciones.value.trim(),
      pliegues,
    };
  }

  function basicasCompletas(datos) {
    return (
      datos.peso_kg !== null &&
      datos.estatura_cm !== null &&
      datos.perimetro_cintura_cm !== null &&
      datos.perimetro_cadera_cm !== null
    );
  }

  function setTextSiCambia(el, texto) {
    if (el && el.textContent !== texto) {
      el.textContent = texto;
    }
  }

  function pintarClase(elemento, texto) {
    const nuevoTexto = texto || '';
    setTextSiCambia(elemento, nuevoTexto);
    let claseEstado = 'clase';
    if (nuevoTexto) {
      const t = nuevoTexto.toLowerCase();
      if (t.includes('normal') || t.includes('esperado') || t.includes('atlético') || t.includes('aceptable') || t.includes('bajo')) {
        claseEstado = 'clase ok';
      } else if (t.includes('elevado') || t.includes('obesidad')) {
        claseEstado = 'clase alto';
      } else {
        claseEstado = 'clase medio';
      }
    }
    if (elemento.className !== claseEstado) {
      elemento.className = claseEstado;
    }
  }

  function limpiarResultados() {
    setTextSiCambia(document.getElementById('etiqueta-formula'), 'Sin calcular');
    if (panelVacio) panelVacio.hidden = false;
    if (panelContenido) panelContenido.hidden = true;
    document.getElementById('dona-arco').setAttribute('stroke-dasharray', `0 ${CIRCUNFERENCIA}`);
    document.getElementById('bloque-vitales').hidden = true;
    document.getElementById('res-recomendaciones').innerHTML = '';
    document.getElementById('res-advertencias').hidden = true;
    ultimoHashVitales = '';
    ultimoHashZonas = '';
    ultimoHashAdv = '';
    ultimoHashRecs = '';
  }

  function mostrarAlertas(alertas) {
    const caja = document.getElementById('alertas');
    const hash = JSON.stringify(alertas || []);
    if (hash === ultimoHashAlertas) return;
    ultimoHashAlertas = hash;

    document.querySelectorAll('.input-invalido').forEach((el) => {
      el.classList.remove('input-invalido');
    });

    if (!alertas || !alertas.length) {
      caja.hidden = true;
      caja.innerHTML = '';
      return;
    }

    alertas.forEach((a) => {
      const clave = a.campo || a.sitio;
      if (!clave) return;
      const el = document.getElementById(clave) || document.querySelector(`[data-pliegue="${clave}"]`);
      if (el) el.classList.add('input-invalido');
    });

    caja.hidden = false;
    caja.innerHTML =
      '<strong>Revisa los siguientes valores:</strong><ul>' +
      alertas.map((a) => `<li>${a.mensaje}</li>`).join('') +
      '</ul>';
  }

  function pintarResultados(respuesta) {
    if (!respuesta.valido) {
      mostrarAlertas(respuesta.alertas);
      if (panelContenido && !panelContenido.hidden) return;
      limpiarResultados();
      return;
    }

    requestAnimationFrame(() => {
      mostrarAlertas([]);
      if (panelVacio && !panelVacio.hidden) panelVacio.hidden = true;
      if (panelContenido && panelContenido.hidden) panelContenido.hidden = false;

      const r = respuesta.resultado;
      const nombresFormula = {
        faulkner: 'Faulkner',
        durnin_womersley: 'Durnin-Womersley',
        slaughter: 'Slaughter',
        jackson_pollock_3: 'Jackson-Pollock 3',
        yuhasz: 'Yuhasz (6 pliegues)',
        ninguna: 'Sin pliegues completos',
      };
      setTextSiCambia(
        document.getElementById('etiqueta-formula'),
        nombresFormula[r.formula_utilizada] || r.formula_utilizada
      );

      setTextSiCambia(document.getElementById('res-imc'), r.imc.toFixed(1));
      setTextSiCambia(document.getElementById('res-icc'), r.icc.toFixed(3));
      setTextSiCambia(document.getElementById('res-ica'), r.ica.toFixed(3));
      pintarClase(document.getElementById('res-clase-imc'), r.clasificacion_imc);
      pintarClase(document.getElementById('res-clase-icc'), r.clasificacion_icc);
      pintarClase(document.getElementById('res-clase-ica'), r.clasificacion_ica);

      setTextSiCambia(document.getElementById('res-tmb'), Math.round(r.tmb_kcal).toLocaleString('es-CL'));
      setTextSiCambia(document.getElementById('res-get'), Math.round(r.get_kcal).toLocaleString('es-CL'));
      const optAct = campos.nivel_actividad.options[campos.nivel_actividad.selectedIndex];
      setTextSiCambia(
        document.getElementById('res-nivel-label'),
        optAct ? optAct.text.split('(')[0].trim() : ''
      );

      const arco = document.getElementById('dona-arco');
      const donaBox = document.querySelector('.dona-contenedor');
      const leyendaBox = document.querySelector('.leyenda-dona');
      if (r.pct_masa_grasa !== null) {
        if (donaBox && donaBox.hidden) donaBox.hidden = false;
        if (leyendaBox && leyendaBox.hidden) leyendaBox.hidden = false;
        setTextSiCambia(document.getElementById('res-pct-grasa'), `${r.pct_masa_grasa.toFixed(1)}%`);
        setTextSiCambia(document.getElementById('res-kg-grasa'), `${r.kg_masa_grasa.toFixed(1)} kg`);
        setTextSiCambia(document.getElementById('res-kg-magra'), `${r.kg_masa_libre_grasa.toFixed(1)} kg`);
        setTextSiCambia(document.getElementById('res-exceso-grasa'), `${(r.exceso_grasa_kg || 0).toFixed(1)} kg`);
        setTextSiCambia(document.getElementById('res-grasa-detalle'), `${r.pct_masa_grasa.toFixed(1)} %`);
        pintarClase(document.getElementById('res-clase-grasa'), r.clasificacion_grasa);
        const largo = Math.min(Math.max(r.pct_masa_grasa / 100, 0), 1) * CIRCUNFERENCIA;
        const dash = `${largo.toFixed(1)} ${CIRCUNFERENCIA.toFixed(1)}`;
        if (arco.getAttribute('stroke-dasharray') !== dash) {
          arco.setAttribute('stroke-dasharray', dash);
        }
      } else {
        if (donaBox && !donaBox.hidden) donaBox.hidden = true;
        if (leyendaBox && !leyendaBox.hidden) leyendaBox.hidden = true;
        setTextSiCambia(document.getElementById('res-grasa-detalle'), 'Pendiente de pliegues');
        pintarClase(document.getElementById('res-clase-grasa'), '');
        arco.setAttribute('stroke-dasharray', `0 ${CIRCUNFERENCIA}`);
      }

      const bloqueVitales = document.getElementById('bloque-vitales');
      const tieneZonas = r.zonas_karvonen && r.zonas_karvonen.length > 0;
      const tienePam = r.pam_mmhg !== null && r.pam_mmhg !== undefined;
      if (tieneZonas || tienePam) {
        bloqueVitales.hidden = false;
        const partes = [];
        if (tienePam) partes.push(`PAM: <strong>${r.pam_mmhg} mmHg</strong> (${r.clasificacion_pa})`);
        if (r.fc_max) partes.push(`FC Máx: <strong>${r.fc_max} lpm</strong> · Reserva: <strong>${r.fc_reserva} lpm</strong>`);
        const htmlVitales = partes.join(' · ');
        if (htmlVitales !== ultimoHashVitales) {
          ultimoHashVitales = htmlVitales;
          document.getElementById('res-vitales-resumen').innerHTML = htmlVitales;
        }

        const htmlZonas = tieneZonas
          ? r.zonas_karvonen
              .map(
                (z) => `
                <div class="zona-fila">
                  <span><strong>${z.zona}</strong> <small>(${z.porcentaje})</small></span>
                  <span class="zona-lpm">${z.rango_lpm}</span>
                </div>`
              )
              .join('')
          : '';
        if (htmlZonas !== ultimoHashZonas) {
          ultimoHashZonas = htmlZonas;
          document.getElementById('lista-zonas').innerHTML = htmlZonas;
        }
      } else {
        bloqueVitales.hidden = true;
        ultimoHashVitales = '';
        ultimoHashZonas = '';
      }

      const adv = document.getElementById('res-advertencias');
      const htmlAdv = r.advertencias && r.advertencias.length
        ? r.advertencias.map((t) => `<p>${t}</p>`).join('')
        : '';
      if (htmlAdv !== ultimoHashAdv) {
        ultimoHashAdv = htmlAdv;
        adv.hidden = !htmlAdv;
        adv.innerHTML = htmlAdv;
      }

      const rec = document.getElementById('res-recomendaciones');
      const listaRecs = respuesta.recomendaciones || [];
      const objetivosHtml = [];
      const clinicasHtml = [];
      let disclaimerHtml = '';

      listaRecs.forEach((p) => {
        if (p.startsWith('Este informe entrega información educativa')) {
          disclaimerHtml = `<p class="reco-disclaimer">${p}</p>`;
          return;
        }
        const idxDosPuntos = p.indexOf(':');
        const titulo = idxDosPuntos > -1 ? p.slice(0, idxDosPuntos).trim() : 'Sugerencia';
        const cuerpo = idxDosPuntos > -1 ? p.slice(idxDosPuntos + 1).trim() : p;
        const esObjetivo = p.startsWith('Objetivo') || p.startsWith('En base a tu objetivo');

        const tarjeta = `
          <div class="reco-card ${esObjetivo ? 'objetivo' : 'clinica'}">
            <div class="reco-card-header">${titulo}</div>
            <p class="reco-card-body">${cuerpo}</p>
          </div>
        `;
        if (esObjetivo) objetivosHtml.push(tarjeta);
        else clinicasHtml.push(tarjeta);
      });

      let htmlFinal = '';
      if (objetivosHtml.length) {
        htmlFinal += `<h3 class="reco-titulo-seccion">Plan por objetivos seleccionados</h3>` + objetivosHtml.join('');
      }
      if (clinicasHtml.length) {
        htmlFinal += `<h3 class="reco-titulo-seccion">Observaciones clínicas y hábitos</h3>` + clinicasHtml.join('');
      }
      htmlFinal += disclaimerHtml;

      if (htmlFinal !== ultimoHashRecs) {
        ultimoHashRecs = htmlFinal;
        rec.innerHTML = htmlFinal;
      }
    });
  }

  async function recalcular() {
    const datos = recolectar();
    if (!basicasCompletas(datos)) {
      if (controladorPeticion) controladorPeticion.abort();
      mostrarAlertas([]);
      limpiarResultados();
      return;
    }

    if (controladorPeticion) {
      controladorPeticion.abort();
    }
    controladorPeticion = new AbortController();

    try {
      const resp = await fetch('/api/calcular', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(datos),
        signal: controladorPeticion.signal,
      });
      if (!resp.ok) return;
      const json = await resp.json();
      pintarResultados(json);
    } catch (err) {
      if (err.name !== 'AbortError') {
        console.error(err);
      }
    }
  }

  function programarCalculo(demora = 420) {
    clearTimeout(temporizador);
    temporizador = setTimeout(recalcular, demora);
  }

  formulario.addEventListener('keydown', (ev) => {
    if (ev.key === 'Tab' && temporizador !== null) {
      programarCalculo(420);
    }
  });

  formulario.addEventListener('input', (ev) => {
    if (['nombre_completo', 'rut_id', 'observaciones'].includes(ev.target.id)) {
      return;
    }
    programarCalculo(420);
  });

  formulario.addEventListener('change', (ev) => {
    const el = ev.target;
    if (el.tagName === 'INPUT' && el.type !== 'checkbox' && el.type !== 'radio' && el.type !== 'date') {
      return;
    }
    if (el.id === 'ecuacion' || el.id === 'sexo') {
      actualizarVisibilidadPliegues();
    }
    programarCalculo(320);
  });

  const btnAlternar = document.getElementById('btn-alternar-pliegues');
  if (btnAlternar) {
    btnAlternar.addEventListener('click', () => {
      mostrarTodos = !mostrarTodos;
      actualizarVisibilidadPliegues(true);
    });
  }

  document.querySelectorAll('[data-abrir-carpeta]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await AntrApp.publicar('/api/reportes/abrir-carpeta', {});
    });
  });

  formulario.addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const datos = recolectar();
    const boton = document.getElementById('btn-guardar');
    boton.disabled = true;

    const respuesta = await AntrApp.publicar('/api/evaluaciones?abrir_pdf=true', datos);
    boton.disabled = false;

    if (!respuesta.ok) {
      const detalle = respuesta.datos && respuesta.datos.detail;
      AntrApp.avisar(detalle || 'No se pudo guardar la evaluación', 'error');
      return;
    }
    if (!respuesta.datos.valido) {
      mostrarAlertas(respuesta.datos.alertas);
      AntrApp.avisar('Revisa los campos marcados antes de guardar', 'error');
      return;
    }

    pintarResultados(respuesta.datos);
    const id = respuesta.datos.evaluacion_id;
    const enlace = document.getElementById('enlace-pdf');
    enlace.href = `/api/evaluaciones/${id}/pdf`;
    enlace.hidden = false;
    AntrApp.avisar(`Evaluación #${String(id).padStart(4, '0')} guardada y PDF abierto`, 'ok');
  });

  if (campos.fecha_evaluacion && !campos.fecha_evaluacion.value) {
    const hoy = new Date();
    const yyyy = hoy.getFullYear();
    const mm = String(hoy.getMonth() + 1).padStart(2, '0');
    const dd = String(hoy.getDate()).padStart(2, '0');
    campos.fecha_evaluacion.value = `${yyyy}-${mm}-${dd}`;
  }

  actualizarVisibilidadPliegues(true);
  limpiarResultados();
})();