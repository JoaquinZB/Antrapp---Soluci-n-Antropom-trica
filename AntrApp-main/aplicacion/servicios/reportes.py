import base64
import io
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape
from xhtml2pdf import pisa

from ..configuracion import DIRECTORIO_PLANTILLAS, directorio_reportes
from ..dominio.catalogos import ECUACIONES, NIVELES_ACTIVIDAD, OBJETIVOS_ENTRENAMIENTO, SITIOS_PLIEGUE
from ..dominio.ecuaciones import calcular_karvonen, calcular_presion, edad_en_anios
from . import graficos

_entorno = Environment(
    loader=FileSystemLoader(str(DIRECTORIO_PLANTILLAS)),
    autoescape=select_autoescape(["html", "xml"]),
)


def _uri_datos(png: Optional[bytes], mime: str = "image/png") -> Optional[str]:
    if not png:
        return None
    return f"data:{mime};base64," + base64.b64encode(png).decode("ascii")


def _cargar_logo_personalizado(config: Any) -> Optional[str]:
    ruta_str = getattr(config, "ruta_logo", None) if config else None
    if not ruta_str:
        return None
    ruta = Path(ruta_str)
    if not ruta.exists() or not ruta.is_file():
        return None
    try:
        datos = ruta.read_bytes()
        ext = ruta.suffix.lower()
        if ext == ".webp":
            from PIL import Image

            img = Image.open(io.BytesIO(datos)).convert("RGBA")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return _uri_datos(buf.getvalue(), "image/png")
        mime = mimetypes.guess_type(ruta.name)[0] or "image/png"
        return _uri_datos(datos, mime)
    except Exception:
        return None


def _fecha(valor: Any, formato: str = "%d-%m-%Y") -> str:
    if valor is None:
        return "—"
    try:
        return valor.strftime(formato)
    except AttributeError:
        return str(valor)


def _numero(valor: Any, decimales: int = 1) -> str:
    if valor is None:
        return "—"
    try:
        return f"{float(valor):.{decimales}f}"
    except (TypeError, ValueError):
        return str(valor)


def ruta_archivo_reporte(ficha: dict[str, Any]) -> Path:
    evaluado = ficha["evaluado"]
    evaluacion = ficha["evaluacion"]
    config = ficha.get("config")
    ruta_custom = getattr(config, "directorio_pdf", None) if config else None
    carpeta = directorio_reportes(ruta_custom)
    nombre = f"{evaluacion.id:04d}_{evaluado.rut_id}.pdf".replace("/", "-").replace(" ", "_")
    return carpeta / nombre


def generar_pdf(ficha: dict[str, Any], guardar_copia: bool = True) -> tuple[bytes, Optional[Path]]:
    evaluado = ficha["evaluado"]
    evaluacion = ficha["evaluacion"]
    resultado = ficha["resultado"]
    config = ficha["config"]

    imagen_dona = _uri_datos(
        graficos.dona_composicion(
            getattr(resultado, "kg_masa_grasa", None),
            getattr(resultado, "kg_masa_libre_grasa", None),
        )
    )
    imagen_barra = _uri_datos(graficos.barra_imc(getattr(resultado, "imc", None)))
    imagen_logo = _cargar_logo_personalizado(config) or _uri_datos(graficos.logo_png(160))

    edad = edad_en_anios(getattr(evaluado, "fecha_nacimiento", None), getattr(evaluacion, "fecha_evaluacion", None))
    fc_reposo = getattr(evaluacion, "fc_reposo", None)
    pas = getattr(evaluacion, "pas_mmhg", None)
    pad = getattr(evaluacion, "pad_mmhg", None)
    pam, clasif_pa = calcular_presion(pas, pad)
    fc_max, fc_res, zonas = calcular_karvonen(edad, fc_reposo)

    objetivos_raw = [o for o in (getattr(evaluacion, "objetivos", "") or "").split(",") if o]
    objetivos_nombres = [
        OBJETIVOS_ENTRENAMIENTO.get(o, {}).get("nombre", o) for o in objetivos_raw
    ]
    nivel_act = getattr(evaluacion, "nivel_actividad", "moderado") or "moderado"
    nivel_nombre = NIVELES_ACTIVIDAD.get(nivel_act, {}).get("nombre", nivel_act)

    contexto = {
        "evaluado": evaluado,
        "evaluacion": evaluacion,
        "resultado": resultado,
        "config": config,
        "edad": edad,
        "estatura_cm": round(float(evaluacion.talla_m) * 100.0, 1),
        "nivel_actividad_nombre": nivel_nombre,
        "objetivos_nombres": objetivos_nombres,
        "pam_mmhg": pam,
        "clasificacion_pa": clasif_pa,
        "fc_max": fc_max,
        "fc_reserva": fc_res,
        "zonas_karvonen": zonas,
        "pliegues": [
            {
                "nombre": SITIOS_PLIEGUE.get(p.sitio, {}).get("nombre", p.sitio.title()),
                "valor": _numero(p.valor_mm, 1),
            }
            for p in ficha["pliegues"]
        ],
        "imagen_dona": imagen_dona,
        "imagen_barra": imagen_barra,
        "imagen_logo": imagen_logo,
        "ecuacion_nombre": ECUACIONES.get(
            getattr(resultado, "formula_utilizada", "") or "", {}
        ).get("nombre", "—"),
        "recomendaciones": (resultado.recomendaciones or "").split("\n\n") if resultado else [],
        "fecha_emision": _fecha(datetime.now(), "%d-%m-%Y %H:%M"),
        "fecha_nacimiento": _fecha(getattr(evaluado, "fecha_nacimiento", None)),
        "sexo_texto": "Masculino" if getattr(evaluado, "sexo", "M") == "M" else "Femenino",
        "numero": _numero,
    }

    html = _entorno.get_template("pdf/reporte.html").render(**contexto)

    bufer = io.BytesIO()
    estado = pisa.CreatePDF(src=html, dest=bufer, encoding="utf-8")
    if estado.err:
        raise RuntimeError("No se pudo renderizar el PDF del reporte.")
    contenido = bufer.getvalue()
    bufer.close()

    ruta_guardada: Optional[Path] = None
    if guardar_copia:
        ruta_guardada = ruta_archivo_reporte(ficha)
        ruta_guardada.write_bytes(contenido)

    return contenido, ruta_guardada