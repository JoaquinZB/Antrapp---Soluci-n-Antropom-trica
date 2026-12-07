# AntrApp — estructura del proyecto

Aplicación de escritorio **100% offline** para evaluar composición corporal:
interfaz web local servida por FastAPI en `127.0.0.1`, persistencia en SQLite y
reportes PDF pedagógicos generados en el propio equipo.

- Versión: 0.1.0
- Alcance cubierto: RF01–RF09 y RNF01–RNF05
- Estado: funcional; verificado con 23 pruebas automatizadas y un PDF de muestra

El código está escrito íntegramente en español: nombres de módulos, funciones,
variables, clases, rutas y estilos. Solo se conservan en su forma original los
nombres propios de las librerías (`SQLModel`, `FastAPI`, `Field`, `Session`,
`Depends`, `APIRouter`, `TemplateResponse`, `matplotlib`) y el prefijo `test_`
que pytest exige para descubrir las pruebas.

---

## 1. Stack

| Componente | Tecnología | Rol |
|---|---|---|
| Ventana de escritorio | pywebview | Ventana nativa sin barra de navegador |
| Servidor local | FastAPI + uvicorn | Sirve la interfaz y la API en `127.0.0.1` |
| Persistencia | SQLModel + SQLite | Archivo único local, sin servidor |
| Plantillas | Jinja2 | Render de las 5 pantallas y del PDF |
| PDF | xhtml2pdf | HTML/CSS → PDF, Python puro |
| Gráficos | matplotlib (Agg) | Dona de composición y barra de IMC |
| Empaquetado | PyInstaller | Ejecutable portable para Windows |
| Pruebas | pytest + httpx | Dominio y flujo HTTP completo |

Sin CDN, sin build step de JavaScript, sin dependencias nativas externas.

---

## 2. Estructura de carpetas

```
pindorito/
├── run.py                       Punto de entrada ejecutable (usado por PyInstaller)
├── requirements.txt
├── README.md
├── ESTRUCTURA.md
├── build/
│   └── antrapp.spec             Especificación de PyInstaller
├── aplicacion/
│   ├── configuracion.py         Rutas, puerto, directorios de datos
│   ├── principal.py             Instancia FastAPI, montaje de estáticos, ciclo de vida
│   ├── escritorio.py            Lanzador: uvicorn en hilo + ventana pywebview
│   ├── bd.py                    Motor SQLite, inicio de BD, sesiones
│   ├── modelos.py               Tablas SQLModel
│   ├── esquemas.py              Contratos Pydantic de la API
│   ├── plantillas_jinja.py      Entorno Jinja2 compartido
│   ├── dominio/                 Reglas de negocio puras (sin IO)
│   │   ├── catalogos.py         Sitios de pliegues, ecuaciones, rangos, clasificaciones
│   │   ├── ecuaciones.py        IMC, ICC, Faulkner, Durnin-Womersley, Siri
│   │   ├── validacion.py        Rangos biológicos (RF03)
│   │   └── recomendaciones.py   Bloques educativos contextuales (RF05)
│   ├── servicios/               Casos de uso
│   │   ├── evaluaciones.py      Calcular, guardar, historial, búsqueda, panel
│   │   ├── graficos.py          PNG de la dona y de la barra de IMC
│   │   └── reportes.py          Render del PDF
│   ├── rutas/
│   │   ├── vistas.py            Pantallas HTML
│   │   └── api.py               Endpoints JSON y descargas
│   ├── plantillas/
│   │   ├── base.html            Layout con navegación lateral
│   │   ├── inicio.html          Panel de inicio (RF-UI 0)
│   │   ├── nuevo.html           Nueva toma de medidas (RF01–RF05)
│   │   ├── historial.html       Listado y filtro de evaluados (RF07)
│   │   ├── detalle.html         Ficha, evolución y re-emisión de PDF
│   │   ├── guia.html            Manual ISAK (RF08)
│   │   ├── config.html          Configuración y respaldo (RF09)
│   │   └── pdf/reporte.html     Plantilla del informe
│   └── estaticos/
│       ├── logo.svg             Marca vectorial
│       ├── css/estilos.css      Sistema visual completo
│       └── js/
│           ├── comun.js         Utilidades compartidas
│           ├── nuevo.js         Cálculo en vivo y guardado
│           └── configuracion.js Guardado de configuración
├── pruebas/
│   ├── conftest.py              Base de datos temporal aislada
│   ├── test_ecuaciones.py       Casos de referencia del motor de cálculo
│   └── test_api.py              Flujo completo, validación y PDF
├── datos/                       Creado al primer arranque: antrrapp.db
├── reportes/                    Copias de los PDF emitidos
└── respaldos/                   Reservado para copias de la base
```

Las carpetas `datos/`, `reportes/` y `respaldos/` se crean solas y no se
versionan.

---

## 3. Cómo ejecutarlo en macOS (desarrollo)

```bash
cd /Users/ignacia/Desktop/pindorito
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python run.py                        # ventana nativa (pywebview)
python -m aplicacion.escritorio --web  # o solo el servidor, para abrir en el navegador
```

Si el puerto 8765 está ocupado, la aplicación busca el siguiente libre
automáticamente.

### Pruebas

```bash
python -m pytest pruebas -q
```

Resultado esperado: `23 passed`.

---

## 4. Cómo probarlo en Windows

### 4.1 Preparar el entorno

1. Instalar **Python 3.12 de 64 bits** desde <https://www.python.org/downloads/windows/>.
   Marcar la casilla **"Add python.exe to PATH"** durante la instalación.
2. Copiar la carpeta completa del proyecto al PC Windows (sin `.venv`, que es de macOS).
3. Abrir **PowerShell** en esa carpeta.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> Si PowerShell bloquea la activación, ejecutar una vez:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 4.2 Ejecutar

```powershell
python run.py
```

Se abre una ventana nativa con la aplicación. Para verla en el navegador:

```powershell
python -m aplicacion.escritorio --web
```

### 4.3 Verificar

```powershell
python -m pytest pruebas -q
```

Probar manualmente: nueva medida → guardar → descargar PDF → revisar historial.

### 4.4 Requisito del sistema

pywebview en Windows usa **WebView2**, que viene preinstalado en Windows 10 y 11
actualizados. Si la ventana no abre, instalar el runtime gratuito
"Microsoft Edge WebView2 Runtime" desde la página de Microsoft.

---

## 5. Cómo generar el `.exe`

Desde la raíz del proyecto, con el entorno virtual activo:

```powershell
pip install pyinstaller
pyinstaller build/antrapp.spec --noconfirm
```

Resultado: `dist\AntrApp\AntrApp.exe`.

La carpeta `dist\AntrApp\` completa es el producto portable: se copia a
cualquier PC Windows 64 bits y funciona sin instalar Python.

Notas:

- Se usa modo **carpeta** (no un solo archivo) porque es el más confiable con
  matplotlib y reportlab, y arranca más rápido.
- Si necesitas un único `.exe`, cambia en `build/antrapp.spec` a un `EXE`
  onefile, pero espera un arranque más lento y más falsos positivos de antivirus.
- Python 3.14 aún no está soportado por PyInstaller en todas las plataformas;
  usa 3.12.

---

## 6. Dónde viven los datos

Todo queda junto al ejecutable (o en la raíz del proyecto en desarrollo):

| Ruta | Contenido |
|---|---|
| `datos/antrapp.db` | Base SQLite con evaluados, evaluaciones, pliegues y resultados |
| `reportes/` | Copia de cada PDF emitido |
| `respaldos/` | Espacio para copias manuales |

Nada se transmite a internet. El respaldo se descarga desde
**Configuración → Descargar respaldo .db**, o copiando el archivo directamente.

Variables de entorno opcionales:

| Variable | Efecto |
|---|---|
| `ANTRAPP_BD` | Ruta alternativa del archivo `.db` |
| `ANTRAPP_PUERTO` | Puerto inicial distinto de 8765 |

---

## 7. Modelo de datos

```
configuracion_evaluador (1 fila)
    id, nombre_profesional, titulo_rol, ecuacion_defecto, ruta_logo, fecha_actualizacion

evaluado
    id, rut_id (único), nombre_completo, fecha_nacimiento, sexo, fecha_registro
        1 ── N

evaluacion
    id, evaluado_id (FK), fecha_evaluacion, peso_kg, talla_m,
    perimetro_cintura_cm, perimetro_cadera_cm, perimetro_brazo_cm, observaciones
        1 ── N

pliegue
    id, evaluacion_id (FK), sitio, valor_mm
        1 ── 1

resultado_evaluacion
    id, evaluacion_id (FK único), formula_utilizada, imc, icc,
    pct_masa_grasa, kg_masa_grasa, kg_masa_libre_grasa,
    clasificacion_imc, clasificacion_icc, clasificacion_grasa, recomendaciones
```

### Desviación deliberada respecto al MER entregado

El MER del documento define **cuatro pliegues fijos** (tricipital, subescapular,
suprailíaco, abdominal). Ese conjunto sirve para Faulkner, pero
**Durnin-Womersley necesita bíceps** en lugar de abdominal. Con columnas fijas,
Durnin-Womersley sería imposible de calcular.

Por eso los pliegues se normalizan en la tabla `pliegue`. Esto permite Faulkner,
Durnin-Womersley y el conjunto ISAK completo sin migrar el esquema. La tabla
equivalente al MER original sigue existiendo de forma implícita: los cuatro
sitios de Faulkner se consultan como un subconjunto.

---

## 8. Ecuaciones y validación

### Cálculo

| Indicador | Fórmula |
|---|---|
| IMC | `peso / talla²` |
| ICC | `cintura / cadera` |
| Faulkner (1986) | `(Σ 4 pliegues) × 0.153 + 5.783` |
| Durnin-Womersley (1974) | `D = c − m × log10(Σ 4 pliegues)` con coeficientes por sexo y edad |
| Siri (1961) | `%grasa = 495 / D − 450` |
| Masa grasa | `peso × %grasa / 100` |
| Masa libre de grasa | `peso − masa grasa` |

Sitios requeridos:

- **Faulkner:** tricipital, subescapular, suprailíaco, abdominal
- **Durnin-Womersley:** bíceps, tricipital, subescapular, suprailíaco

### Rangos biológicos (RF03)

| Medida | Rango aceptado |
|---|---|
| Peso | 20–300 kg |
| Talla | 1.00–2.50 m |
| Cintura / cadera | 30–200 cm |
| Brazo | 10–70 cm |
| Pliegue | 1–80 mm |
| Edad | 10–100 años |

Cualquier valor fuera de rango **bloquea el cálculo** y devuelve la alerta por
campo. Si aun así se intenta guardar, la API rechaza la operación.

---

## 9. Endpoints

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Panel de inicio |
| GET | `/nuevo` | Formulario de evaluación |
| GET | `/historial` | Listado de evaluados (filtro `?busqueda=`) |
| GET | `/historial/{id}` | Ficha y evolución |
| GET | `/guia` | Manual ISAK |
| GET | `/config` | Configuración |
| POST | `/api/calcular` | Valida y calcula sin guardar |
| POST | `/api/evaluaciones` | Calcula y persiste |
| GET | `/api/evaluaciones/{id}/pdf` | Descarga el reporte |
| GET | `/api/buscar?busqueda=` | Búsqueda de evaluados |
| GET/POST | `/api/config` | Leer / guardar configuración |
| GET | `/api/respaldo` | Descarga el archivo `.db` |

Los archivos estáticos se sirven bajo `/estaticos/`.

---

## 10. Trazabilidad de requerimientos

| RF | Dónde se implementa |
|---|---|
| RF01 Gestión de evaluados | `servicios/evaluaciones.py` (`_resolver_evaluado`), `historial.html` |
| RF02 Registro de evaluación | `nuevo.html` + `evaluaciones.guardar` |
| RF03 Validación biológica | `dominio/validacion.py` |
| RF04 Cálculo automático | `dominio/ecuaciones.py` |
| RF05 Recomendaciones | `dominio/recomendaciones.py` |
| RF06 Exportación PDF | `servicios/reportes.py` + `plantillas/pdf/reporte.html` |
| RF07 Historial y comparativa | `detalle.html`, `evaluaciones.historial` |
| RF08 Guía de mediciones | `guia.html` |
| RF09 Configuración y respaldo | `config.html`, `/api/config`, `/api/respaldo` |
| RNF01 Offline | Todo local, sin CDN ni llamadas externas |
| RNF02 Rendimiento | Cálculo en memoria, PDF verificado bajo 5 s |
| RNF03 Usabilidad | Teclado numérico, `inputmode="decimal"`, validación en vivo |
| RNF04 Privacidad | SQLite local, sin red |
| RNF05 Mantenibilidad | Capas dominio / servicios / rutas desacopladas |

---

## 11. Decisiones técnicas relevantes

1. **Gráficos embebidos como `data:` URI.** xhtml2pdf restringe la lectura de
   archivos fuera del directorio del documento. Embeber el PNG en base64 hace
   el PDF autocontenido y funciona igual empaquetado.
2. **`sa_type=DateTime` en los campos de fecha.** SQLModel mapea `datetime` a
   `UTCDateTime`, que exige zona horaria. Al ser una app local de un solo
   equipo, se guarda hora local sin zona.
3. **CSS del PDF basado en tablas.** xhtml2pdf no implementa flexbox ni grid.
4. **Sin framework de frontend.** JavaScript plano: cero dependencias, cero
   build step, empaquetado simple.
5. **Puerto libre automático.** Si 8765 está ocupado, se busca el siguiente.
6. **Código sin comentarios.** Toda la documentación vive en este archivo y en
   el `README.md`; el código se mantiene limpio y legible por nombres.

---

## 12. Problemas comunes

| Síntoma | Causa / solución |
|---|---|
| La ventana no abre en Windows | Falta WebView2 Runtime. Instalarlo desde Microsoft. |
| `ModuleNotFoundError: aplicacion` | Ejecutar desde la raíz del proyecto, no desde dentro de `aplicacion/`. |
| El PDF sale sin gráficos | Debe renderizarse con el `reportes.py` actual (imágenes en base64). |
| Antivirus marca el `.exe` | Falso positivo típico de PyInstaller. Firmar o usar modo carpeta. |
| Primera ejecución lenta | matplotlib construye su caché de fuentes una sola vez. |
| `pytest` falla al importar | Activar el entorno virtual antes de ejecutar. |

---

## 13. Próximos pasos sugeridos

1. Validar las fórmulas y los rangos con los kinesiólogos asesores.
2. Probar el `.exe` en un Windows limpio, sin Python instalado.
3. Definir si se incluye logotipo/firma en el PDF (`ruta_logo` ya existe en el
   modelo, falta la carga desde la interfaz).
4. Medir la usabilidad con la escala SUS, meta > 80 puntos.
