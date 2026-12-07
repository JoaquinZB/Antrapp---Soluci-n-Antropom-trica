from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from .configuracion import ruta_bd
from .modelos import ConfiguracionEvaluador

_motor = None


def obtener_motor():
    global _motor
    if _motor is None:
        _motor = create_engine(
            f"sqlite:///{ruta_bd()}",
            connect_args={"check_same_thread": False},
        )
    return _motor


def reiniciar_motor() -> None:
    global _motor
    if _motor is not None:
        _motor.dispose()
    _motor = None


def _asegurar_columnas(motor) -> None:
    columnas_extra = {
        "configuracion_evaluador": {
            "directorio_pdf": "TEXT DEFAULT ''",
        },
        "evaluacion": {
            "nivel_actividad": "TEXT DEFAULT 'moderado'",
            "fc_reposo": "INTEGER",
            "pas_mmhg": "INTEGER",
            "pad_mmhg": "INTEGER",
            "objetivos": "TEXT DEFAULT ''",
        },
        "resultado_evaluacion": {
            "ica": "REAL DEFAULT 0.0",
            "exceso_grasa_kg": "REAL",
            "tmb_kcal": "REAL",
            "get_kcal": "REAL",
            "pam_mmhg": "REAL",
            "fc_max": "INTEGER",
            "clasificacion_ica": "TEXT DEFAULT ''",
        },
    }
    with motor.begin() as conn:
        for tabla, columnas in columnas_extra.items():
            existentes = {
                fila[1] for fila in conn.execute(text(f"PRAGMA table_info({tabla})")).fetchall()
            }
            if not existentes:
                continue
            for col, definicion in columnas.items():
                if col not in existentes:
                    conn.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {col} {definicion}"))


def iniciar_bd() -> None:
    motor = obtener_motor()
    SQLModel.metadata.create_all(motor)
    _asegurar_columnas(motor)
    with Session(motor) as sesion:
        if sesion.get(ConfiguracionEvaluador, 1) is None:
            sesion.add(ConfiguracionEvaluador(id=1))
            sesion.commit()


@contextmanager
def ambito_sesion() -> Iterator[Session]:
    with Session(obtener_motor()) as sesion:
        yield sesion


def obtener_sesion() -> Iterator[Session]:
    with Session(obtener_motor()) as sesion:
        yield sesion