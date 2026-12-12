from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from fastapi.responses import HTMLResponse, RedirectResponse

from ..bd import obtener_sesion
from ..configuracion import (
    AUTOR_CORREO,
    AUTOR_NOMBRE,
    DIRECTORIO_PLANTILLAS,
    NOMBRE_APP,
    SUBTITULO_APP,
    VERSION_APP,
    resolver_directorio_reportes,
    ruta_licencia,
)
from ..dominio.catalogos import (
    ANAMNESIS_CAMPOS,
    CONTORNOS_OPCIONALES,
    ECUACIONES,
    LADOS,
    NIVELES_ACTIVIDAD,
    OBJETIVOS_ENTRENAMIENTO,
    SITIOS_PLIEGUE,
    TABAQUISMO,
    campo_lado,
)
from ..dominio.ecuaciones import clasificar_pam
from ..modelos import ConfiguracionEvaluador, Evaluado
from ..servicios import evaluaciones, seguimiento
from ..servicios.licencia import licencia_activa, obtener_id_equipo

enrutador = APIRouter(tags=["vistas"])
plantillas = Jinja2Templates(directory=str(DIRECTORIO_PLANTILLAS))


def _base_contexto(sesion: Session) -> dict:
    config = sesion.get(ConfiguracionEvaluador, 1)
    ruta_custom = getattr(config, "directorio_pdf", None) if config else None
    carpeta, disponible = resolver_directorio_reportes(ruta_custom)
    return {
        "nombre_app": NOMBRE_APP,
        "subtitulo_app": SUBTITULO_APP,
        "version_app": VERSION_APP,
        "config": config,
        "ruta_reportes": str(carpeta),
        "carpeta_disponible": disponible,
        "autor_nombre": AUTOR_NOMBRE,
        "autor_correo": AUTOR_CORREO,
    }


@enrutador.get("/", response_class=HTMLResponse)
def inicio(request: Request, sesion: Session = Depends(obtener_sesion)):
    ctx = _base_contexto(sesion)
    ctx.update(evaluaciones.resumen_panel(sesion))
    return plantillas.TemplateResponse(request, "inicio.html", ctx)


@enrutador.get("/nuevo", response_class=HTMLResponse)
def nueva_evaluacion(
    request: Request,
    evaluado_id: int | None = None,
    sesion: Session = Depends(obtener_sesion),
):
    ctx = _base_contexto(sesion)
    evaluado = sesion.get(Evaluado, evaluado_id) if evaluado_id else None
    previas = evaluaciones.historial(evaluado.id, sesion) if evaluado else []
    ctx.update(
        {
            "evaluado": evaluado,
            "previa": previas[0]["evaluacion"] if previas else None,
            "anamnesis_campos": ANAMNESIS_CAMPOS,
            "tabaquismo": TABAQUISMO,
            "contornos": CONTORNOS_OPCIONALES,
            "lados": LADOS,
            "campo_lado": campo_lado,
            "ecuaciones": ECUACIONES,
            "sitios": SITIOS_PLIEGUE,
            "sitios_pliegue": SITIOS_PLIEGUE,
            "niveles_actividad": NIVELES_ACTIVIDAD,
            "objetivos_entrenamiento": OBJETIVOS_ENTRENAMIENTO,
        }
    )
    return plantillas.TemplateResponse(request, "nuevo.html", ctx)


@enrutador.get("/historial", response_class=HTMLResponse)
def historial(
    request: Request,
    busqueda: str = "",
    sesion: Session = Depends(obtener_sesion),
):
    ctx = _base_contexto(sesion)
    encontrados = evaluaciones.buscar_evaluados(busqueda, sesion, limite=100)
    ctx.update(
        {
            "evaluados": encontrados,
            "controles": evaluaciones.resumen_controles(encontrados, sesion),
            "termino": busqueda,
        }
    )
    return plantillas.TemplateResponse(request, "historial.html", ctx)


@enrutador.get("/historial/{evaluado_id}", response_class=HTMLResponse)
def detalle_evaluado(
    request: Request,
    evaluado_id: int,
    sesion: Session = Depends(obtener_sesion),
):
    evaluado = sesion.get(Evaluado, evaluado_id)
    if evaluado is None:
        raise HTTPException(status_code=404, detail="Evaluado no encontrado")

    fichas = evaluaciones.historial(evaluado_id, sesion)
    for i, ficha in enumerate(fichas):
        ficha["delta"] = None
        if i + 1 < len(fichas):
            act = ficha["resultado"].pct_masa_grasa if ficha["resultado"] else None
            ant = fichas[i + 1]["resultado"].pct_masa_grasa if fichas[i + 1]["resultado"] else None
            if act is not None and ant is not None:
                ficha["delta"] = round(act - ant, 1)

    ctx = _base_contexto(sesion)
    ctx.update(
        {
            "evaluado": evaluado,
            "fichas": fichas,
            "seguimiento": seguimiento.construir(evaluado_id, sesion),
        }
    )
    if fichas:
        ultima, resultado = fichas[0]["evaluacion"], fichas[0]["resultado"]
        ctx.update(
            {
                "anamnesis": evaluaciones.resumen_anamnesis(ultima),
                "contornos": evaluaciones.resumen_contornos(ultima),
                "pam_clasificacion": clasificar_pam(resultado.pam_mmhg) if resultado else None,
            }
        )
    return plantillas.TemplateResponse(request, "detalle.html", ctx)


@enrutador.get("/guia", response_class=HTMLResponse)
def guia(request: Request, sesion: Session = Depends(obtener_sesion)):
    ctx = _base_contexto(sesion)
    ctx.update(
        {
            "ecuaciones": ECUACIONES,
            "sitios": SITIOS_PLIEGUE,
            "sitios_pliegue": SITIOS_PLIEGUE,
        }
    )
    return plantillas.TemplateResponse(request, "guia.html", ctx)


@enrutador.get("/config", response_class=HTMLResponse)
def configuracion(request: Request, sesion: Session = Depends(obtener_sesion)):
    ctx = _base_contexto(sesion)
    total = len(sesion.exec(select(Evaluado)).all())
    ctx.update(
        {
            "ecuaciones": ECUACIONES,
            "total_evaluados": total,
            "id_equipo": obtener_id_equipo(),
            "licencia_ok": licencia_activa(ruta_licencia()),
        }
    )
    return plantillas.TemplateResponse(request, "config.html", ctx)

@enrutador.get("/activar", response_class=HTMLResponse)
def pantalla_activar(request: Request, sesion: Session = Depends(obtener_sesion)):
    if licencia_activa(ruta_licencia()):
        return RedirectResponse(url="/", status_code=303)
    ctx = _base_contexto(sesion)
    ctx.update({"id_equipo": obtener_id_equipo()})
    return plantillas.TemplateResponse(request, "activar.html", ctx)
