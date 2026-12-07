import os
import tempfile
from pathlib import Path

_carpeta = tempfile.mkdtemp(prefix="antrapp-pruebas-")
os.environ["ANTRAPP_BD"] = str(Path(_carpeta) / "pruebas.db")

import pytest
from fastapi.testclient import TestClient

from aplicacion.bd import iniciar_bd, reiniciar_motor
from aplicacion.principal import aplicacion


@pytest.fixture(scope="session")
def cliente():
    reiniciar_motor()
    iniciar_bd()
    with TestClient(aplicacion) as prueba:
        yield prueba
