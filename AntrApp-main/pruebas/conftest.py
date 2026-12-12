import os
import tempfile
from pathlib import Path

# Todo lo que escriban las pruebas (base, PDF, respaldos, licencia) queda fuera del proyecto.
_carpeta = Path(tempfile.mkdtemp(prefix="antrapp-pruebas-"))
os.environ["ANTRAPP_BASE"] = str(_carpeta)
os.environ["ANTRAPP_BD"] = str(_carpeta / "pruebas.db")

import pytest
from fastapi.testclient import TestClient

from aplicacion.bd import iniciar_bd, reiniciar_motor
from aplicacion.configuracion import ruta_licencia
from aplicacion.principal import aplicacion
from aplicacion.rutas import api
from aplicacion.servicios.licencia import generar_serial_para_equipo, guardar_licencia, obtener_id_equipo


@pytest.fixture(scope="session")
def cliente():
    guardar_licencia(ruta_licencia(), generar_serial_para_equipo(obtener_id_equipo()))
    reiniciar_motor()
    iniciar_bd()
    with TestClient(aplicacion) as prueba:
        yield prueba


@pytest.fixture(autouse=True)
def no_abrir_programas(monkeypatch):
    """Las pruebas no deben abrir el visor de PDF ni el explorador."""
    abiertos = []
    monkeypatch.setattr(api, "_abrir_en_sistema", lambda ruta: abiertos.append(ruta) or True)
    return abiertos
