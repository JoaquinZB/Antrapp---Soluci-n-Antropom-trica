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
    nivel_actividad: document.getElementById('nivel_actividad'),
    fc_reposo: document.getElementById('fc_reposo'),
    pas_mmhg: document.getElementById('pas_mmhg'),
    pad_mmhg: document.getElementById('pad_mmhg'),
    ecuacion: document.getElementById('ecuacion'),
    observaciones: document.getElementById('observaciones'),
    tabaquismo: document.getElementById('tabaquismo'),
    cigarrillos_dia: document.getElementById('cigarrillos_dia'),
    anios_fumando: document.getElementById('anios_fumando'),
  };

  const panelVacio = document.getElementById('estado-vacio-resultados');
  const panelContenido = document.getElementById('contenido-resultados');
  const tarjetasPliegues = Array.from(document.querySelectorAll('.pliegue-card'));
  const inputsContornos = Array.from(document.querySelectorAll('[data-contorno]'));
  const textosAnamnesis = Array.from(document.querySelectorAll('[data-anamnesis]'));
  const modulos = Array.from(document.querySelectorAll('[data-modulo]'));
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

  // ---------- Módulos opcionales plegables ----------
  function abrirModulo(el) {
    const modulo = el && el.closest('[data-modulo]');
    if (modulo) modulo.open = true;
  }

  function actualizarModulos() {
    modulos.forEach((modulo) => {
      const llenos = Array.from(modulo.querySelectorAll('input, textarea, select')).filter((el) => {
        if (el.id === 'ecuacion' || 'check' in el.dataset || el.closest('[data-solo-fumador][hidden]')) return false;
        return el.type === 'checkbox' ? el.checked : el.value.trim() !== '';
      }).length;
      const estado = modulo.querySelector('[data-estado]');
      setTextSiCambia(estado, llenos ? `${llenos} ${llenos === 1 ? 'dato' : 'datos'}` : '');
      modulo.classList.toggle('con-datos', llenos > 0);
    });
  }

  const btnModulos = document.getElementById('btn-modulos');
  function rotularBotonModulos() {
    btnModulos.textContent = modulos.every((m) => m.open) ? 'Cerrar todos' : 'Abrir todos';
  }
  btnModulos.addEventListener('click', () => {
    const abrir = !modulos.every((m) => m.open);
    modulos.forEach((m) => { m.open = abrir; });
  });
  modulos.forEach((m) => m.addEventListener('toggle', rotularBotonModulos));

  // ---------- Fichas existentes ----------
  const banner = document.getElementById('banner-ficha');
  const bannerAviso = document.getElementById('banner-aviso');
  let fichaSugerida = null;
  let rutDeFicha = campos.evaluado_id.value ? campos.rut_id.value.trim() : '';

  function resumenControles(f) {
    if (!f.controles) return 'sin controles todavía';
    return `${f.controles} ${f.controles === 1 ? 'control' : 'controles'}, último el ${f.ultimo}`;
  }

  async function usarFicha(id) {
    const respuesta = await AntrApp.peticion(`/api/evaluados/${id}/previa`);
    if (!respuesta.ok) {
      AntrApp.avisar(AntrApp.detalle(respuesta, 'No se pudo cargar la ficha'), 'error');
      return;
    }
    const f = respuesta.datos;
    campos.evaluado_id.value = f.id;
    campos.nombre_completo.value = f.nombre_completo;
    campos.rut_id.value = f.rut_id;
    campos.sexo.value = f.sexo;
    if (f.fecha_nacimiento) campos.fecha_nacimiento.value = f.fecha_nacimiento;
    // Solo se completan los antecedentes vacíos: lo ya escrito en este control manda.
    const fumadorVacio = !campos.tabaquismo.value;
    Object.entries(f.anamnesis).forEach(([campo, valor]) => {
      const el = document.getElementById(campo);
      const deTabaco = ['tabaquismo', 'cigarrillos_dia', 'anios_fumando'].includes(campo);
      if (el && valor && (deTabaco ? fumadorVacio : !el.value.trim())) el.value = valor;
    });
    rutDeFicha = f.rut_id;

    const texto = document.getElementById('banner-texto');
    const nombre = document.createElement('strong');
    nombre.textContent = f.nombre_completo;
    texto.replaceChildren('Nuevo control para ', nombre, ` (${f.rut_id}) · ${resumenControles(f)}`);
    document.getElementById('banner-ver').href = `/historial/${f.id}`;
    banner.hidden = false;
    bannerAviso.hidden = true;
    actualizarVisibilidadPliegues();
    actualizarDerivados();
    programarCalculo(0);
  }

  function soltarFicha() {
    campos.evaluado_id.value = '';
    rutDeFicha = '';
    banner.hidden = true;
  }

  // Al terminar de escribir: autocompleta si calza el RUT, avisa si solo hay coincidencia.
  async function revisarExistente(porRut) {
    const escrito = (porRut ? campos.rut_id : campos.nombre_completo).value.trim();
    bannerAviso.hidden = true;
    if (!escrito || campos.evaluado_id.value) return;
    const respuesta = await AntrApp.peticion(`/api/buscar?limite=100&busqueda=${encodeURIComponent(escrito)}`);
    if (!respuesta.ok || campos.evaluado_id.value) return;
    const f = respuesta.datos.find((e) => (porRut ? e.mismo_rut : e.mismo_nombre));
    if (!f) return;
    const nombre = campos.nombre_completo.value.trim();
    if (porRut && (!nombre || AntrApp.plano(nombre) === AntrApp.plano(f.nombre_completo))) {
      await usarFicha(f.id);
      AntrApp.avisar(`${f.nombre_completo} ya tiene ficha: se completaron sus datos`, 'ok');
      return;
    }
    fichaSugerida = f.id;
    document.getElementById('banner-aviso-texto').textContent = porRut
      ? `Este RUT / identificador ya pertenece a ${f.nombre_completo} (${resumenControles(f)}).`
      : `Ya existe una ficha de ${f.nombre_completo} con RUT / ID ${f.rut_id} (${resumenControles(f)}).`;
    bannerAviso.hidden = false;
  }

  document.getElementById('btn-usar-ficha').addEventListener('click', () => usarFicha(fichaSugerida));
  campos.rut_id.addEventListener('input', () => {
    if (campos.evaluado_id.value && campos.rut_id.value.trim() !== rutDeFicha) soltarFicha();
  });
  campos.rut_id.addEventListener('change', () => revisarExistente(true));
  campos.nombre_completo.addEventListener('change', () => revisarExistente(false));
  [campos.nombre_completo, campos.rut_id].forEach((entrada) => {
    AntrApp.sugerir(entrada, {
      alElegir: (f) => usarFicha(f.id),
      detalle: resumenControles,
      activo: () => !campos.evaluado_id.value,
    });
  });

  function fuma() {
    return ['fumador', 'exfumador'].includes(campos.tabaquismo.value);
  }

  // Valores derivados que se muestran junto a sus campos, sin esperar las medidas básicas.
  function actualizarDerivados() {
    document.querySelectorAll('[data-solo-fumador]').forEach((el) => {
      el.hidden = !fuma();
    });
    const cigarrillos = numero(campos.cigarrillos_dia);
    const anios = numero(campos.anios_fumando);
    setTextSiCambia(
      document.getElementById('ipa_calculado'),
      cigarrillos !== null && anios !== null ? ((cigarrillos * anios) / 20).toFixed(1) : '—'
    );

    const pas = entero(campos.pas_mmhg);
    const pad = entero(campos.pad_mmhg);
    setTextSiCambia(
      document.getElementById('pam_calculada'),
      pas !== null && pad !== null && pad < pas ? (pad + (pas - pad) / 3).toFixed(1) : '—'
    );

    document.querySelectorAll('[data-bilateral]').forEach((fila) => {
      const izq = numero(fila.querySelector('[data-lado="izq"]'));
      const der = numero(fila.querySelector('[data-lado="der"]'));
      let texto = '—';
      if (izq !== null && der !== null) {
        const dif = Math.round((der - izq) * 10) / 10;
        texto = `${dif > 0 ? '+' : ''}${dif.toFixed(1)} cm`;
      }
      setTextSiCambia(fila.querySelector('[data-diferencia]'), texto);
    });
    actualizarModulos();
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
      nivel_actividad: campos.nivel_actividad.value,
      fc_reposo: entero(campos.fc_reposo),
      pas_mmhg: entero(campos.pas_mmhg),
      pad_mmhg: entero(campos.pad_mmhg),
      objetivos: objetivosSeleccionados(),
      ecuacion: campos.ecuacion.value,
      observaciones: campos.observaciones.value.trim(),
      ...Object.fromEntries(inputsContornos.map((el) => [el.id, numero(el)])),
      ...Object.fromEntries(textosAnamnesis.map((el) => [el.id, el.value.trim()])),
      tabaquismo: campos.tabaquismo.value,
      cigarrillos_dia: fuma() ? numero(campos.cigarrillos_dia) : null,
      anios_fumando: fuma() ? numero(campos.anios_fumando) : null,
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
      if (t.includes('normal') || t.includes('esperado') || t.includes('atlético') || t.includes('aceptable') || t.includes('habitual') || t.includes('bajo')) {
        claseEstado = 'clase ok';
      } else if (t.includes('elevad') || t.includes('obesidad') || t.includes('intenso') || t.includes('riesgo alto')) {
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
      const clave = (a.campo || a.sitio || '').replace('pliegue.', '');
      if (!clave) return;
      const el = document.getElementById(clave) || document.querySelector(`[data-pliegue="${clave}"]`);
      if (el) el.classList.add('input-invalido');
      abrirModulo(el);
      // Un pliegue con error no puede quedar oculto por la ecuación elegida.
      if (el && el.dataset.pliegue && el.closest('[hidden]')) mostrarTodos = true;
    });
    actualizarVisibilidadPliegues();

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

      const hayPam = r.pam_mmhg !== null && r.pam_mmhg !== undefined;
      const hayIpa = r.ipa !== null && r.ipa !== undefined;
      document.getElementById('bloque-clinico').hidden = !hayPam && !hayIpa;
      document.getElementById('ind-pam').hidden = !hayPam;
      document.getElementById('ind-ipa').hidden = !hayIpa;
      if (hayPam) {
        setTextSiCambia(document.getElementById('res-pam'), r.pam_mmhg.toFixed(1));
        pintarClase(document.getElementById('res-clase-pam'), r.clasificacion_pam);
      }
      if (hayIpa) {
        setTextSiCambia(document.getElementById('res-ipa'), r.ipa.toFixed(1));
        pintarClase(document.getElementById('res-clase-ipa'), r.clasificacion_ipa);
      }

      const bloqueVitales = document.getElementById('bloque-vitales');
      const tieneZonas = r.zonas_karvonen && r.zonas_karvonen.length > 0;
      const tienePam = r.pam_mmhg !== null && r.pam_mmhg !== undefined;
      if (tieneZonas || tienePam) {
        bloqueVitales.hidden = false;
        const partes = [];
        if (tienePam) partes.push(`Presión arterial: <strong>${r.clasificacion_pa}</strong>`);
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
    actualizarDerivados();
    if (['nombre_completo', 'rut_id', 'observaciones'].includes(ev.target.id) || 'anamnesis' in ev.target.dataset) {
      return;
    }
    programarCalculo(420);
  });

  formulario.addEventListener('change', (ev) => {
    const el = ev.target;
    actualizarDerivados();
    if (el.tagName === 'TEXTAREA') return;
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

    // Un número mal escrito llega vacío: se avisa en vez de perder el dato en silencio.
    const ilegible = Array.from(formulario.elements).find((el) => el.validity && el.validity.badInput);
    if (ilegible) {
      if (ilegible.dataset.pliegue && ilegible.closest('[hidden]')) {
        mostrarTodos = true;
        actualizarVisibilidadPliegues(true);
      }
      abrirModulo(ilegible);
      ilegible.classList.add('input-invalido');
      ilegible.focus();
      AntrApp.avisar('Hay un valor mal escrito: revisa el campo marcado', 'error');
      return;
    }

    const datos = recolectar();
    const faltante = !datos.nombre_completo ? campos.nombre_completo : !datos.rut_id ? campos.rut_id : null;
    if (faltante) {
      faltante.focus();
      AntrApp.avisar('El nombre y el RUT / identificador son obligatorios', 'error');
      return;
    }

    clearTimeout(temporizador);
    if (controladorPeticion) controladorPeticion.abort();
    const boton = document.getElementById('btn-guardar');
    boton.disabled = true;
    let respuesta = await AntrApp.publicar('/api/evaluaciones?abrir_pdf=true', datos);
    if (respuesta.estado === 409) {
      // Parece una ficha o un control repetido: decide la persona que evalúa.
      if (!confirm(`${respuesta.datos.detail}\n\n¿Guardar de todas formas?`)) {
        boton.disabled = false;
        AntrApp.avisar('No se guardó: revisa los datos del evaluado', 'error');
        return;
      }
      respuesta = await AntrApp.publicar('/api/evaluaciones?abrir_pdf=true', { ...datos, confirmar_duplicado: true });
    }
    boton.disabled = false;

    if (!respuesta.ok) {
      AntrApp.avisar(AntrApp.detalle(respuesta, 'No se pudo guardar la evaluación'), 'error');
      return;
    }
    if (!respuesta.datos.valido) {
      mostrarAlertas(respuesta.datos.alertas);
      document.getElementById('alertas').scrollIntoView({ block: 'center' });
      AntrApp.avisar('Revisa los campos marcados antes de guardar', 'error');
      return;
    }

    campos.evaluado_id.value = respuesta.datos.evaluado_id;
    rutDeFicha = campos.rut_id.value.trim();
    bannerAviso.hidden = true;
    pintarResultados(respuesta.datos);
    const r = respuesta.datos;
    const enlace = document.getElementById('enlace-pdf');
    enlace.href = `/api/evaluaciones/${r.evaluacion_id}/pdf`;
    enlace.hidden = false;
    const guardada = `Evaluación #${String(r.evaluacion_id).padStart(4, '0')} guardada`;
    if (r.error_pdf) {
      AntrApp.avisar(`${guardada}, pero falló el PDF. ${r.error_pdf} Reintenta con "Abrir PDF".`, 'error');
    } else if (!r.pdf_abierto) {
      AntrApp.avisar(`${guardada}. El PDF no se pudo abrir solo; está en ${r.ruta_pdf}`, 'error');
    } else if (r.aviso_pdf) {
      AntrApp.avisar(`${guardada}. ${r.aviso_pdf}`, 'ok');
    } else {
      AntrApp.avisar(`${guardada} y PDF abierto`, 'ok');
    }
  });

  if (campos.fecha_evaluacion && !campos.fecha_evaluacion.value) {
    const hoy = new Date();
    const yyyy = hoy.getFullYear();
    const mm = String(hoy.getMonth() + 1).padStart(2, '0');
    const dd = String(hoy.getDate()).padStart(2, '0');
    campos.fecha_evaluacion.value = `${yyyy}-${mm}-${dd}`;
  }

  actualizarVisibilidadPliegues(true);
  actualizarDerivados();
  limpiarResultados();
})();
