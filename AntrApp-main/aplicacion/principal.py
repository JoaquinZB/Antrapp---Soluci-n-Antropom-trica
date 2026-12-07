from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .bd import iniciar_bd
from .configuracion import DIRECTORIO_ESTATICOS, NOMBRE_APP, VERSION_APP, ruta_licencia
from .rutas import api, vistas
from .servicios.licencia import licencia_activa


@asynccontextmanager
async def ciclo_vida(_aplicacion: FastAPI):
    iniciar_bd()
    yield


aplicacion = FastAPI(title=NOMBRE_APP, version=VERSION_APP, lifespan=ciclo_vida)


@aplicacion.middleware("http")
async def guardia_licencia(request: Request, call_next):
    ruta = request.url.path
    if (
        ruta.startswith("/estaticos")
        or ruta in {"/activar", "/api/licencia/activar"}
        or licencia_activa(ruta_licencia())
    ):
        return await call_next(request)

    if ruta.startswith("/api/"):
        return JSONResponse(
            status_code=403,
            content={"detail": "Licencia no activada en este equipo."},
        )
    return RedirectResponse(url="/activar", status_code=307)


aplicacion.mount(
    "/estaticos",
    StaticFiles(directory=str(DIRECTORIO_ESTATICOS)),
    name="estaticos",
)
aplicacion.include_router(vistas.enrutador)
aplicacion.include_router(api.enrutador)