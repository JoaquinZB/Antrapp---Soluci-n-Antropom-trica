import base64
import io
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image, ImageChops, ImageDraw, ImageOps
from xhtml2pdf import pisa

from ..configuracion import (
    AUTOR_CORREO,
    AUTOR_NOMBRE,
    DIRECTORIO_PLANTILLAS,
    resolver_directorio_reportes,
)
from ..dominio.catalogos import ECUACIONES, NIVELES_ACTIVIDAD, OBJETIVOS_ENTRENAMIENTO, SITIOS_PLIEGUE
from ..dominio.ecuaciones import calcular_karvonen, calcular_presion, clasificar_pam, edad_en_anios
from . import graficos
from .evaluaciones import resumen_anamnesis, resumen_contornos

registro = logging.getLogger("antrapp")

LOGO_ANCHO_PT = 120
LOGO_ALTO_PT = 50

_entorno = Environment(
    loader=FileSystemLoader(str(DIRECTORIO_PLANTILLAS)),
    autoescape=select_autoescape(["html", "xml"]),
)


def _uri_datos(png: Optional[bytes], mime: str = "image/png") -> Optional[str]:
    if not png:
        return None
    return f"data:{mime};base64," + base64.b64encode(png).decode("ascii")


def _recortar_margen(imagen: Image.Image) -> Image.Image:
    """Quita el margen transparente o de color liso que rodea al logo."""
    caja = imagen.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if caja:
        imagen = imagen.crop(caja)
    ancho, alto = imagen.size
    esquinas = [imagen.getpixel(p) for p in ((0, 0), (ancho - 1, 0), (0, alto - 1), (ancho - 1, alto - 1))]
    if max(max(c) - min(c) for c in zip(*esquinas)) > 12:
        return imagen
    fondo = Image.new("RGBA", imagen.size, esquinas[0])
    diferencia = ImageChops.difference(imagen.convert("RGB"), fondo.convert("RGB")).convert("L")
    caja = diferencia.point(lambda v: 255 if v > 16 else 0).getbbox()
    return imagen.crop(caja) if caja else imagen


def _logo_ajustado(datos: bytes) -> dict[str, Any]:
    """Logo sin márgenes y con su proporción real, listo para calzar en la cabecera."""
    with Image.open(io.BytesIO(datos)) as original:
        imagen = ImageOps.exif_transpose(original).convert("RGBA")
    imagen = _recortar_margen(imagen)
    escala = min(LOGO_ANCHO_PT / imagen.width, LOGO_ALTO_PT / imagen.height)
    ancho_pt, alto_pt = imagen.width * escala, imagen.height * escala
    tamano = (max(1, round(ancho_pt * 5)), max(1, round(alto_pt * 5)))
    imagen = imagen.resize(tamano, Image.LANCZOS)

    # Esquinas apenas redondeadas para que una foto no se vea como un cuadro pegado.
    mascara = Image.new("L", (tamano[0] * 2, tamano[1] * 2), 0)
    ImageDraw.Draw(mascara).rounded_rectangle(
        (0, 0, mascara.width - 1, mascara.height - 1), radius=int(min(mascara.size) * 0.12), fill=255
    )
    imagen.putalpha(ImageChops.multiply(imagen.getchannel("A"), mascara.resize(tamano, Image.LANCZOS)))
    bufer = io.BytesIO()
    imagen.save(bufer, format="PNG")
    return {"uri": _uri_datos(bufer.getvalue()), "ancho": round(ancho_pt, 1), "alto": round(alto_pt, 1)}


def _cargar_logo(config: Any) -> dict[str, Any]:
    ruta = getattr(config, "ruta_logo", None) if config else None
    if ruta:
        try:
            return _logo_ajustado(Path(ruta).read_bytes())
        except Exception:
            registro.exception("No se pudo usar el logo configurado")
    return _logo_ajustado(graficos.logo_png(320))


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


def nombre_archivo_reporte(ficha: dict[str, Any]) -> str:
    """Nombre válido en Windows, sea cual sea el identificador escrito por el usuario."""
    identificador = re.sub(r"[^\w.\-]+", "-", ficha["evaluado"].rut_id).strip(".-_")[:60]
    return f"{ficha['evaluacion'].id:04d}_{identificador or 'sin_id'}.pdf"


def _guardar_copia(ficha: dict[str, Any], contenido: bytes) -> tuple[Optional[Path], Optional[str]]:
    """Escribe el PDF en disco. Devuelve (ruta, aviso); ruta None si fue imposible."""
    ruta_custom = getattr(ficha.get("config"), "directorio_pdf", None)
    try:
        carpeta, disponible = resolver_directorio_reportes(ruta_custom)
        aviso = None if disponible else f"La carpeta configurada no está disponible; se guardó en {carpeta}"
        ruta = carpeta / nombre_archivo_reporte(ficha)
        try:
            ruta.write_bytes(contenido)
        except OSError:
            # Normalmente el PDF anterior está abierto en un visor que lo bloquea.
            ruta = ruta.with_name(f"{ruta.stem}_{datetime.now():%Y%m%d_%H%M%S}.pdf")
            ruta.write_bytes(contenido)
            aviso = aviso or f"El PDF anterior estaba en uso; se guardó como {ruta.name}"
        return ruta, aviso
    except OSError:
        registro.exception("No se pudo escribir el PDF")
        return None, "No se pudo escribir el PDF en el disco. Revisa la carpeta en Configuración."


def generar_pdf(ficha: dict[str, Any]) -> tuple[bytes, Optional[Path], Optional[str]]:
    """Genera el PDF y guarda una copia. Devuelve (contenido, ruta guardada, aviso)."""
    evaluado = ficha["evaluado"]
    evaluacion = ficha["evaluacion"]
    resultado = ficha["resultado"]
    config = ficha["config"]
    if evaluado is None or resultado is None:
        raise RuntimeError("La evaluación no tiene evaluado o resultados asociados.")

    imagen_dona = _uri_datos(
        graficos.dona_composicion(
            getattr(resultado, "kg_masa_grasa", None),
            getattr(resultado, "kg_masa_libre_grasa", None),
        )
    )
    imagen_barra = _uri_datos(graficos.barra_imc(getattr(resultado, "imc", None)))
    logo = _cargar_logo(config)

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
        "clasificacion_pam": clasificar_pam(pam),
        "anamnesis": resumen_anamnesis(evaluacion),
        "contornos": resumen_contornos(evaluacion),
        "autor_nombre": AUTOR_NOMBRE,
        "autor_correo": AUTOR_CORREO,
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
        "logo": logo,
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

    ruta, aviso = _guardar_copia(ficha, contenido)
    return contenido, ruta, aviso
