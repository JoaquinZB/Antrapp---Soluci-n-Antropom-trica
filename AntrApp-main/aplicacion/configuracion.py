import os
import sys
from pathlib import Path
from typing import Optional

DIRECTORIO_PAQUETE = Path(__file__).resolve().parent
DIRECTORIO_ESTATICOS = DIRECTORIO_PAQUETE / "estaticos"
DIRECTORIO_PLANTILLAS = DIRECTORIO_PAQUETE / "plantillas"

NOMBRE_APP = "AntrApp"
VERSION_APP = "1.0.0"
SUBTITULO_APP = "Evaluación antropométrica estandarizada"

SERVIDOR = "127.0.0.1"
PUERTO_PREDETERMINADO = int(os.environ.get("ANTRAPP_PUERTO", "8765"))


def directorio_base() -> Path:
    if getattr(sys, "frozen", False):
        local_app = os.environ.get("LOCALAPPDATA")
        base = Path(local_app) / "AntrApp" if local_app else Path.home() / "AntrApp_Datos"
        base.mkdir(parents=True, exist_ok=True)
        return base
    return DIRECTORIO_PAQUETE.parent


def ruta_bd() -> Path:
    ruta = os.environ.get("ANTRAPP_BD")
    destino = Path(ruta) if ruta else directorio_base() / "datos" / "antrapp.db"
    destino.parent.mkdir(parents=True, exist_ok=True)
    return destino


def directorio_respaldos() -> Path:
    carpeta = directorio_base() / "respaldos"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def directorio_logos() -> Path:
    carpeta = directorio_base() / "datos" / "logos"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def ruta_licencia() -> Path:
    return directorio_base() / "licencia.key"


def directorio_reportes(ruta_personalizada: Optional[str] = None) -> Path:
    if ruta_personalizada and str(ruta_personalizada).strip():
        carpeta = Path(str(ruta_personalizada).strip()).expanduser()
    elif getattr(sys, "frozen", False):
        carpeta = Path.home() / "Documents" / "AntrApp Reportes"
    else:
        carpeta = directorio_base() / "reportes"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta