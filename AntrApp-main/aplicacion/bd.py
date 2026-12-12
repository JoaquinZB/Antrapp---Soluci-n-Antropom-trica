import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from .configuracion import directorio_respaldos, ruta_bd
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


def _valor_por_defecto(columna) -> str:
    """Literal SQL del valor por defecto escalar definido en el modelo, si existe."""
    valor = columna.default.arg if columna.default is not None and columna.default.is_scalar else None
    if valor is None:
        return ""
    if isinstance(valor, str):
        return " DEFAULT '" + valor.replace("'", "''") + "'"
    return f" DEFAULT {valor}"


def _asegurar_columnas(motor) -> None:
    """Agrega a bases antiguas cualquier columna nueva declarada en los modelos."""
    with motor.begin() as conn:
        for tabla in SQLModel.metadata.sorted_tables:
            existentes = {
                fila[1] for fila in conn.execute(text(f"PRAGMA table_info({tabla.name})")).fetchall()
            }
            if not existentes:
                continue
            for columna in tabla.columns:
                if columna.name in existentes:
                    continue
                tipo = columna.type.compile(motor.dialect)
                conn.execute(
                    text(
                        f"ALTER TABLE {tabla.name} ADD COLUMN {columna.name} "
                        f"{tipo}{_valor_por_defecto(columna)}"
                    )
                )


def respaldar_bd(prefijo: str) -> Optional[Path]:
    """Copia consistente de la base actual en la carpeta de respaldos."""
    origen = ruta_bd()
    if not origen.exists():
        return None
    destino = directorio_respaldos() / f"{prefijo}_{datetime.now():%Y%m%d_%H%M%S_%f}.db"
    with closing(sqlite3.connect(origen)) as actual, closing(sqlite3.connect(destino)) as copia:
        actual.backup(copia)
    return destino


def _limpiar_huerfanos(motor) -> None:
    """Quita pliegues y resultados de controles que ya no existen.

    SQLite reutiliza los id eliminados: un resto huérfano bloquea el guardado de
    un control nuevo o le traspasa pliegues de otra persona.
    """
    condicion = "evaluacion_id NOT IN (SELECT id FROM evaluacion)"
    tablas = ("pliegue", "resultado_evaluacion")
    with motor.connect() as conn:
        total = sum(
            conn.execute(text(f"SELECT COUNT(*) FROM {t} WHERE {condicion}")).scalar_one()
            for t in tablas
        )
    if not total:
        return
    respaldar_bd("pre_limpieza")
    with motor.begin() as conn:
        for tabla in tablas:
            conn.execute(text(f"DELETE FROM {tabla} WHERE {condicion}"))


def iniciar_bd() -> None:
    motor = obtener_motor()
    SQLModel.metadata.create_all(motor)
    _asegurar_columnas(motor)
    _limpiar_huerfanos(motor)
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
