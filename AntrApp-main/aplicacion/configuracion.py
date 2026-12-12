import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

DIRECTORIO_PAQUETE = Path(__file__).resolve().parent
DIRECTORIO_ESTATICOS = DIRECTORIO_PAQUETE / "estaticos"
DIRECTORIO_PLANTILLAS = DIRECTORIO_PAQUETE / "plantillas"

NOMBRE_APP = "AntrApp"
VERSION_APP = "1.2.1"
SUBTITULO_APP = "Evaluación antropométrica estandarizada"
AUTOR_NOMBRE = "Joaquín Zapata Bustos"
AUTOR_CORREO = "Joaquinzabu@gmail.com"

SERVIDOR = "127.0.0.1"
PUERTO_PREDETERMINADO = int(os.environ.get("ANTRAPP_PUERTO", "8765"))


def directorio_base() -> Path:
    alternativa = os.environ.get("ANTRAPP_BASE")
    if alternativa:
        base = Path(alternativa)
        base.mkdir(parents=True, exist_ok=True)
        return base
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


def _carpeta_utilizable(carpeta: Path) -> bool:
    """Crea la carpeta si hace falta y comprueba que realmente se pueda escribir."""
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=carpeta):
            return True
    except OSError:
        return False


def resolver_directorio_reportes(ruta_personalizada: Optional[str] = None) -> tuple[Path, bool]:
    """Devuelve (carpeta, es_la_solicitada). Nunca falla por una carpeta inaccesible."""
    elegida = str(ruta_personalizada or "").strip()
    if elegida:
        carpeta = Path(elegida).expanduser()
        if carpeta.is_absolute() and _carpeta_utilizable(carpeta):
            return carpeta, True

    interna = directorio_base() / "reportes"
    if getattr(sys, "frozen", False):
        documentos = Path.home() / "Documents" / "AntrApp Reportes"
        if _carpeta_utilizable(documentos):
            return documentos, not elegida
    interna.mkdir(parents=True, exist_ok=True)
    return interna, not elegida


def directorio_reportes(ruta_personalizada: Optional[str] = None) -> Path:
    return resolver_directorio_reportes(ruta_personalizada)[0]
