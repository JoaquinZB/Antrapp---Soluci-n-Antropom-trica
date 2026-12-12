import logging
import os
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from PIL import Image
from pydantic import BaseModel
from sqlmodel import Session, select

from ..bd import iniciar_bd, obtener_sesion, reiniciar_motor, respaldar_bd
from ..configuracion import (
    directorio_logos,
    directorio_reportes,
    directorio_respaldos,
    resolver_directorio_reportes,
    ruta_bd,
    ruta_licencia,
)
from ..dominio.catalogos import ANAMNESIS_CAMPOS
from ..esquemas import ConfiguracionEntrada, EvaluacionEntrada
from ..modelos import ConfiguracionEvaluador, Evaluacion, Evaluado
from ..servicios import evaluaciones, reportes
from ..servicios.licencia import guardar_licencia

enrutador = APIRouter(prefix="/api", tags=["api"])
registro = logging.getLogger("antrapp")


def _abrir_en_sistema(ruta: Path) -> bool:
    try:
        if sys.platform == "win32":
            os.startfile(str(ruta))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(ruta)])
        else:
            subprocess.Popen(["xdg-open", str(ruta)])
        return True
    except Exception:
        registro.exception("No se pudo abrir %s", ruta)
        return False


@enrutador.post("/calcular")
def calcular(payload: EvaluacionEntrada):
    return evaluaciones.preparar(payload)


@enrutador.post("/evaluaciones")
def crear_evaluacion(
    payload: EvaluacionEntrada,
    abrir_pdf: bool = Query(default=True),
    sesion: Session = Depends(obtener_sesion),
):
    try:
        resultado = evaluaciones.guardar(payload, sesion)
    except evaluaciones.EvaluacionDuplicada as duplicada:
        raise HTTPException(status_code=409, detail=str(duplicada)) from duplicada
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    if resultado.get("valido") and resultado.get("evaluacion_id"):
        # La evaluación ya quedó guardada: un problema con el PDF se informa, no la invalida.
        resultado.update(_emitir_pdf(resultado["evaluacion_id"], sesion, abrir_pdf))

    return resultado


def _emitir_pdf(evaluacion_id: int, sesion: Session, abrir: bool) -> dict:
    estado = {"ruta_pdf": None, "pdf_abierto": False, "aviso_pdf": None, "error_pdf": None}
    try:
        ficha = evaluaciones.obtener_ficha(evaluacion_id, sesion)
        _, ruta_pdf, aviso = reportes.generar_pdf(ficha)
    except Exception:
        registro.exception("No se pudo generar el PDF de la evaluación %s", evaluacion_id)
        estado["error_pdf"] = "No se pudo generar el PDF."
        return estado
    if ruta_pdf is None:
        estado["error_pdf"] = aviso
        return estado
    estado["aviso_pdf"] = aviso
    estado["ruta_pdf"] = str(ruta_pdf)
    if abrir:
        estado["pdf_abierto"] = _abrir_en_sistema(ruta_pdf)
    return estado


@enrutador.post("/evaluaciones/{evaluacion_id}/pdf/abrir")
def abrir_pdf_evaluacion(
    evaluacion_id: int,
    abrir: bool = Query(default=True),
    sesion: Session = Depends(obtener_sesion),
):
    if sesion.get(Evaluacion, evaluacion_id) is None:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    estado = _emitir_pdf(evaluacion_id, sesion, abrir)
    if estado["error_pdf"]:
        raise HTTPException(status_code=500, detail=estado["error_pdf"])
    return estado


@enrutador.get("/evaluaciones/{evaluacion_id}/pdf")
def descargar_pdf(evaluacion_id: int, sesion: Session = Depends(obtener_sesion)):
    ficha = evaluaciones.obtener_ficha(evaluacion_id, sesion)
    if ficha is None:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    try:
        contenido, _, _ = reportes.generar_pdf(ficha)
    except Exception as error:
        registro.exception("No se pudo generar el PDF de la evaluación %s", evaluacion_id)
        raise HTTPException(status_code=500, detail="No se pudo generar el PDF.") from error

    nombre = f"antrapp_reporte_{evaluacion_id:04d}.pdf"
    return StreamingResponse(
        BytesIO(contenido),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@enrutador.post("/reportes/abrir-carpeta")
def abrir_carpeta_reportes(sesion: Session = Depends(obtener_sesion)):
    config = sesion.get(ConfiguracionEvaluador, 1)
    ruta_custom = getattr(config, "directorio_pdf", None) if config else None
    carpeta = directorio_reportes(ruta_custom)
    return {"ok": _abrir_en_sistema(carpeta), "ruta": str(carpeta)}


@enrutador.post("/config/seleccionar-carpeta")
def seleccionar_carpeta_pdf(sesion: Session = Depends(obtener_sesion)):
    config = sesion.get(ConfiguracionEvaluador, 1)
    inicial = (
        getattr(config, "directorio_pdf", None)
        if config and getattr(config, "directorio_pdf", None)
        else str(directorio_reportes())
    )
    try:
        import tkinter as tk
        from tkinter import filedialog

        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        elegida = filedialog.askdirectory(
            title="Seleccionar carpeta para guardar los PDF de AntrApp",
            initialdir=inicial,
        )
        raiz.destroy()
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"No se pudo abrir el selector: {error}") from error

    return {"ok": True, "ruta": elegida or ""}


@enrutador.get("/buscar")
def buscar(
    busqueda: str = Query(default=""),
    limite: int = Query(default=30, ge=1, le=100),
    sesion: Session = Depends(obtener_sesion),
):
    encontrados = evaluaciones.buscar_evaluados(busqueda, sesion, limite=limite)
    controles = evaluaciones.resumen_controles(encontrados, sesion)
    rut, nombre = evaluaciones.normalizar_rut(busqueda), evaluaciones.normalizar_texto(busqueda)
    return [
        {
            "id": e.id,
            "rut_id": e.rut_id,
            "nombre_completo": e.nombre_completo,
            "mismo_rut": bool(rut) and evaluaciones.normalizar_rut(e.rut_id) == rut,
            "mismo_nombre": bool(nombre) and evaluaciones.normalizar_texto(e.nombre_completo) == nombre,
            **controles[e.id],
        }
        for e in encontrados
    ]


@enrutador.get("/evaluados/{evaluado_id}/previa")
def datos_previos(evaluado_id: int, sesion: Session = Depends(obtener_sesion)):
    """Datos para autocompletar un nuevo control de alguien que ya tiene ficha."""
    evaluado = sesion.get(Evaluado, evaluado_id)
    if evaluado is None:
        raise HTTPException(status_code=404, detail="Evaluado no encontrado")
    previas = evaluaciones.historial(evaluado_id, sesion)
    anamnesis = {}
    if previas:
        ultima = previas[0]["evaluacion"]
        campos = [c["campo"] for c in ANAMNESIS_CAMPOS if c["campo"] != "motivo_consulta"]
        campos += ["tabaquismo", "cigarrillos_dia", "anios_fumando"]
        anamnesis = {campo: getattr(ultima, campo) for campo in campos}
    return {
        "id": evaluado.id,
        "rut_id": evaluado.rut_id,
        "nombre_completo": evaluado.nombre_completo,
        "fecha_nacimiento": evaluado.fecha_nacimiento,
        "sexo": evaluado.sexo,
        "anamnesis": anamnesis,
        **evaluaciones.resumen_controles([evaluado], sesion)[evaluado.id],
    }


@enrutador.get("/config")
def leer_config(sesion: Session = Depends(obtener_sesion)):
    return sesion.get(ConfiguracionEvaluador, 1)


@enrutador.post("/config")
def guardar_config(payload: ConfiguracionEntrada, sesion: Session = Depends(obtener_sesion)):
    config = sesion.get(ConfiguracionEvaluador, 1) or ConfiguracionEvaluador(id=1)
    config.nombre_profesional = payload.nombre_profesional
    config.titulo_rol = payload.titulo_rol
    config.ecuacion_defecto = payload.ecuacion_defecto
    config.directorio_pdf = (payload.directorio_pdf or "").strip()
    config.fecha_actualizacion = datetime.now()
    sesion.add(config)
    sesion.commit()
    sesion.refresh(config)
    carpeta, disponible = resolver_directorio_reportes(config.directorio_pdf)
    aviso = None
    if not disponible:
        aviso = f"No se puede escribir en la carpeta elegida. Los PDF se guardarán en: {carpeta}"
    return {"ok": True, "config": config, "ruta_activa": str(carpeta), "aviso": aviso}


@enrutador.post("/config/logo")
async def subir_logo_profesional(
    archivo: UploadFile = File(...),
    sesion: Session = Depends(obtener_sesion),
):
    ext = Path(archivo.filename or "").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=400, detail="Formato no soportado. Usa PNG, JPG o WEBP.")

    contenido = await archivo.read()
    try:
        with Image.open(BytesIO(contenido)) as imagen:
            imagen.verify()
    except Exception as error:
        raise HTTPException(status_code=400, detail="El archivo no es una imagen válida.") from error

    destino = directorio_logos() / f"logo_evaluador{ext}"
    for viejo in directorio_logos().glob("logo_evaluador.*"):
        viejo.unlink(missing_ok=True)
    destino.write_bytes(contenido)

    cfg = sesion.get(ConfiguracionEvaluador, 1) or ConfiguracionEvaluador(id=1)
    cfg.ruta_logo = str(destino)
    cfg.fecha_actualizacion = datetime.now()
    sesion.add(cfg)
    sesion.commit()
    return {"ok": True}


@enrutador.get("/config/logo")
def obtener_logo_profesional(sesion: Session = Depends(obtener_sesion)):
    cfg = sesion.get(ConfiguracionEvaluador, 1)
    if not cfg or not cfg.ruta_logo or not Path(cfg.ruta_logo).exists():
        raise HTTPException(status_code=404, detail="Sin logo configurado")
    return FileResponse(cfg.ruta_logo)


@enrutador.delete("/config/logo")
def eliminar_logo_profesional(sesion: Session = Depends(obtener_sesion)):
    cfg = sesion.get(ConfiguracionEvaluador, 1)
    if cfg and cfg.ruta_logo:
        Path(cfg.ruta_logo).unlink(missing_ok=True)
        cfg.ruta_logo = None
        cfg.fecha_actualizacion = datetime.now()
        sesion.add(cfg)
        sesion.commit()
    return {"ok": True}


class PeticionSerial(BaseModel):
    serial: str


@enrutador.post("/licencia/activar")
def activar_licencia_endpoint(datos: PeticionSerial):
    if not guardar_licencia(ruta_licencia(), datos.serial):
        raise HTTPException(status_code=400, detail="El serial no corresponde a este equipo.")
    return {"ok": True, "activada": True}


@enrutador.get("/respaldo")
def respaldar(sesion: Session = Depends(obtener_sesion)):
    origen = ruta_bd()
    if not origen.exists():
        raise HTTPException(status_code=404, detail="La base de datos aún no existe")
    sesion.commit()
    nombre = f"antrapp_respaldo_{datetime.now():%Y%m%d_%H%M}.db"
    return FileResponse(origen, media_type="application/octet-stream", filename=nombre)


@enrutador.post("/respaldo/restaurar")
async def restaurar_respaldo_bd(archivo: UploadFile = File(...)):
    contenido = await archivo.read()
    if len(contenido) < 100 or not contenido.startswith(b"SQLite format 3\x00"):
        raise HTTPException(status_code=400, detail="El archivo seleccionado no es una base SQLite válida.")

    temporal = directorio_respaldos() / f"temp_validacion_{datetime.now():%Y%m%d_%H%M%S}.db"
    temporal.write_bytes(contenido)
    try:
        with closing(sqlite3.connect(temporal)) as conn:
            integra = conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
            tablas = {
                r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
    except sqlite3.Error:
        integra, tablas = False, set()
    if not integra:
        temporal.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="El archivo SQLite está dañado.")
    if not {"evaluado", "evaluacion"}.issubset(tablas):
        temporal.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="La base de datos no contiene tablas de AntrApp.")

    bd_actual = ruta_bd()
    copia_seguridad = respaldar_bd("pre_restauracion")
    try:
        # Se cierran las conexiones abiertas y se actualiza el esquema del respaldo.
        reiniciar_motor()
        shutil.copyfile(temporal, bd_actual)
        iniciar_bd()
    except Exception as error:
        registro.exception("Falló la restauración del respaldo")
        reiniciar_motor()
        if copia_seguridad is not None:
            shutil.copyfile(copia_seguridad, bd_actual)
        raise HTTPException(
            status_code=500, detail="No se pudo restaurar el respaldo; se conservaron tus datos actuales."
        ) from error
    finally:
        temporal.unlink(missing_ok=True)
    return {"ok": True}


@enrutador.delete("/evaluaciones/{evaluacion_id}")
def eliminar_evaluacion(evaluacion_id: int, sesion: Session = Depends(obtener_sesion)):
    evaluacion = sesion.get(Evaluacion, evaluacion_id)
    if not evaluacion:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")

    evaluaciones.eliminar_evaluacion(evaluacion, sesion)
    sesion.commit()
    return {"ok": True}


class EvaluadoActualizar(BaseModel):
    nombre_completo: str
    rut_id: str
    fecha_nacimiento: date | None = None
    sexo: str


@enrutador.put("/evaluados/{evaluado_id}")
def actualizar_evaluado(
    evaluado_id: int,
    payload: EvaluadoActualizar,
    sesion: Session = Depends(obtener_sesion),
):
    evaluado = sesion.get(Evaluado, evaluado_id)
    if not evaluado:
        raise HTTPException(status_code=404, detail="Evaluado no encontrado")

    nombre = payload.nombre_completo.strip()
    rut = payload.rut_id.strip()
    if not nombre or not rut:
        raise HTTPException(status_code=400, detail="Nombre y RUT/ID son obligatorios")

    duplicado = evaluaciones.evaluado_por_rut(rut, sesion)
    if duplicado and duplicado.id != evaluado_id:
        raise HTTPException(status_code=409, detail=f"Ya existe otro evaluado con RUT/ID {rut}")

    evaluado.nombre_completo = nombre
    evaluado.rut_id = rut
    evaluado.fecha_nacimiento = payload.fecha_nacimiento
    evaluado.sexo = payload.sexo if payload.sexo in ("M", "F") else evaluado.sexo

    sesion.add(evaluado)
    sesion.commit()
    sesion.refresh(evaluado)
    return {"ok": True, "evaluado": evaluado}


@enrutador.delete("/evaluados/{evaluado_id}")
def eliminar_evaluado(evaluado_id: int, sesion: Session = Depends(obtener_sesion)):
    evaluado = sesion.get(Evaluado, evaluado_id)
    if not evaluado:
        raise HTTPException(status_code=404, detail="Evaluado no encontrado")

    evaluaciones_ev = sesion.exec(
        select(Evaluacion).where(Evaluacion.evaluado_id == evaluado_id)
    ).all()
    for ev in evaluaciones_ev:
        evaluaciones.eliminar_evaluacion(ev, sesion)

    sesion.delete(evaluado)
    sesion.commit()
    return {"ok": True}
