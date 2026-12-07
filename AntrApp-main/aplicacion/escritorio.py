import socket
import sys
import threading
import time

import uvicorn

from .configuracion import NOMBRE_APP, PUERTO_PREDETERMINADO, SERVIDOR
from .principal import aplicacion


def puerto_libre(preferido: int, intentos: int = 40) -> int:
    for puerto in range(preferido, preferido + intentos):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socket_tcp:
            socket_tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                socket_tcp.bind((SERVIDOR, puerto))
                return puerto
            except OSError:
                continue
    raise RuntimeError("No se encontró un puerto libre para iniciar AntrApp.")


def esperar_servidor(puerto: int, limite: float = 20.0) -> bool:
    inicio = time.time()
    while time.time() - inicio < limite:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socket_tcp:
            socket_tcp.settimeout(0.3)
            if socket_tcp.connect_ex((SERVIDOR, puerto)) == 0:
                return True
        time.sleep(0.1)
    return False


def principal(argumentos: list[str] | None = None) -> int:
    opciones = argumentos if argumentos is not None else sys.argv[1:]
    puerto = puerto_libre(PUERTO_PREDETERMINADO)
    url = f"http://{SERVIDOR}:{puerto}"

    servidor = uvicorn.Server(
            uvicorn.Config(
                aplicacion,
                host=SERVIDOR,
                port=puerto,
                log_level="warning",
                log_config=None,
                use_colors=False,
            )
        )
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()

    if not esperar_servidor(puerto):
        print("No se pudo iniciar el servidor local de AntrApp.", file=sys.stderr)
        return 1

    if "--web" in opciones:
        print(f"AntrApp disponible en {url}")
        print("Presiona Ctrl+C para detener el servidor.")
        try:
            hilo.join()
        except KeyboardInterrupt:
            servidor.should_exit = True
        return 0

    import webview

    webview.create_window(
        NOMBRE_APP,
        url,
        width=1280,
        height=880,
        min_size=(1024, 720),
    )
    webview.start()
    servidor.should_exit = True
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
