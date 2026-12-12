(function () {
  const formulario = document.getElementById('formulario-config');
  if (!formulario) return;

  const inputRuta = document.getElementById('directorio_pdf');
  const textoRutaActiva = document.getElementById('ruta-activa-pdf');

  const btnElegir = document.getElementById('btn-elegir-carpeta');
  if (btnElegir) {
    btnElegir.addEventListener('click', async () => {
      btnElegir.disabled = true;
      const resp = await AntrApp.publicar('/api/config/seleccionar-carpeta', {});
      btnElegir.disabled = false;
      if (resp.ok && resp.datos && resp.datos.ruta) {
        inputRuta.value = resp.datos.ruta;
        AntrApp.avisar('Presiona "Guardar configuración" para usar esta carpeta', 'ok');
      }
    });
  }

  const btnAbrir = document.getElementById('btn-abrir-carpeta-cfg');
  if (btnAbrir) {
    btnAbrir.addEventListener('click', async () => {
      await AntrApp.publicar('/api/reportes/abrir-carpeta', {});
    });
  }

  formulario.addEventListener('submit', async (evento) => {
    evento.preventDefault();

    const respuesta = await AntrApp.publicar('/api/config', {
      nombre_profesional: document.getElementById('nombre_profesional').value.trim(),
      titulo_rol: document.getElementById('titulo_rol').value.trim(),
      ecuacion_defecto: document.getElementById('ecuacion_defecto').value,
      directorio_pdf: inputRuta.value.trim(),
    });

    if (respuesta.ok) {
      const { ruta_activa: ruta, aviso } = respuesta.datos;
      if (textoRutaActiva && ruta) textoRutaActiva.textContent = ruta;
      AntrApp.avisar(aviso || 'Configuración guardada', aviso ? 'error' : 'ok');
    } else {
      AntrApp.avisar('No se pudo guardar la configuración', 'error');
    }
  });
})();
