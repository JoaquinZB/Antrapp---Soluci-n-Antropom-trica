import ctypes
import os
import socket
import sys
import threading
import time
import urllib.request

import uvicorn

from .configuracion import (
    DIRECTORIO_ESTATICOS,
    NOMBRE_APP,
    PUERTO_PREDETERMINADO,
    SERVIDOR,
)
from .principal import aplicacion

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

if sys.platform == "win32":
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AntrApp.Clinica.Desktop.1")


def puerto_libre(preferido: int, intentos: int = 40) -> int:
    for puerto in range(preferido, preferido + intentos):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socket_tcp:
            socket_tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                socket_tcp.bind((SERVIDOR, puerto))
                return puerto
            except OSError:
                continue
    raise RuntimeError("No se encontró un puerto local disponible para iniciar AntrApp.")


def _esperar_servidor(url: str, timeout: float = 12.0) -> None:
    limite = time.monotonic() + timeout
    while time.monotonic() < limite:
        try:
            with urllib.request.urlopen(url, timeout=0.5):
                return
        except Exception:
            time.sleep(0.1)


def principal() -> None:
    puerto = puerto_libre(PUERTO_PREDETERMINADO)
    url = f"http://{SERVIDOR}:{puerto}"

    servidor = uvicorn.Server(
        uvicorn.Config(
            aplicacion,
            host=SERVIDOR,
            port=puerto,
            log_level="warning",
            log_config=None,
            access_log=False,
            use_colors=False,
        )
    )

    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    _esperar_servidor(url)

    import webview

    ruta_icono = DIRECTORIO_ESTATICOS / "logo.ico"
    webview.create_window(
        NOMBRE_APP,
        url,
        width=1280,
        height=820,
        min_size=(1024, 680),
    )

    try:
        if ruta_icono.exists():
            webview.start(icon=str(ruta_icono))
        else:
            webview.start()
    except TypeError:
        webview.start()
    finally:
        servidor.should_exit = True


iniciar_escritorio = principal
if __name__ == "__main__":
    principal()