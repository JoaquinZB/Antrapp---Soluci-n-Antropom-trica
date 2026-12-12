from datetime import date, datetime
from typing import Optional

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


class ConfiguracionEvaluador(SQLModel, table=True):
    __tablename__ = "configuracion_evaluador"

    id: Optional[int] = Field(default=1, primary_key=True)
    nombre_profesional: str = ""
    titulo_rol: str = ""
    ecuacion_defecto: str = "faulkner"
    directorio_pdf: str = ""
    ruta_logo: Optional[str] = None
    fecha_actualizacion: datetime = Field(default_factory=datetime.now, sa_type=DateTime)


class Evaluado(SQLModel, table=True):
    __tablename__ = "evaluado"

    id: Optional[int] = Field(default=None, primary_key=True)
    rut_id: str = Field(index=True, unique=True)
    nombre_completo: str = Field(index=True)
    fecha_nacimiento: Optional[date] = None
    sexo: str = "M"
    fecha_registro: datetime = Field(default_factory=datetime.now, sa_type=DateTime)


class Evaluacion(SQLModel, table=True):
    __tablename__ = "evaluacion"

    id: Optional[int] = Field(default=None, primary_key=True)
    evaluado_id: int = Field(foreign_key="evaluado.id", index=True)
    fecha_evaluacion: datetime = Field(default_factory=datetime.now, sa_type=DateTime)
    peso_kg: float
    talla_m: float
    perimetro_cintura_cm: float
    perimetro_cadera_cm: float
    perimetro_cuello_cm: Optional[float] = None
    perimetro_torax_cm: Optional[float] = None
    perimetro_brazo_cm: Optional[float] = None
    perimetro_brazo_contraido_cm: Optional[float] = None
    perimetro_antebrazo_cm: Optional[float] = None
    perimetro_muslo_medio_cm: Optional[float] = None
    perimetro_muslo_max_cm: Optional[float] = None
    perimetro_pantorrilla_cm: Optional[float] = None
    perimetro_brazo_izq_cm: Optional[float] = None
    perimetro_brazo_der_cm: Optional[float] = None
    perimetro_brazo_contraido_izq_cm: Optional[float] = None
    perimetro_brazo_contraido_der_cm: Optional[float] = None
    perimetro_antebrazo_izq_cm: Optional[float] = None
    perimetro_antebrazo_der_cm: Optional[float] = None
    perimetro_muslo_medio_izq_cm: Optional[float] = None
    perimetro_muslo_medio_der_cm: Optional[float] = None
    perimetro_muslo_max_izq_cm: Optional[float] = None
    perimetro_muslo_max_der_cm: Optional[float] = None
    perimetro_pantorrilla_izq_cm: Optional[float] = None
    perimetro_pantorrilla_der_cm: Optional[float] = None
    nivel_actividad: str = "moderado"
    fc_reposo: Optional[int] = None
    pas_mmhg: Optional[int] = None
    pad_mmhg: Optional[int] = None
    objetivos: str = ""
    observaciones: str = ""
    motivo_consulta: str = ""
    antecedentes_morbidos: str = ""
    medicamentos: str = ""
    lesiones_cirugias: str = ""
    alergias: str = ""
    habitos: str = ""
    tabaquismo: str = ""
    cigarrillos_dia: Optional[float] = None
    anios_fumando: Optional[float] = None


class Pliegue(SQLModel, table=True):
    __tablename__ = "pliegue"

    id: Optional[int] = Field(default=None, primary_key=True)
    evaluacion_id: int = Field(foreign_key="evaluacion.id", index=True)
    sitio: str = Field(index=True)
    valor_mm: float


class Resultado(SQLModel, table=True):
    __tablename__ = "resultado_evaluacion"

    id: Optional[int] = Field(default=None, primary_key=True)
    evaluacion_id: int = Field(foreign_key="evaluacion.id", unique=True, index=True)
    formula_utilizada: str = ""
    imc: float = 0.0
    icc: float = 0.0
    ica: float = 0.0
    pct_masa_grasa: Optional[float] = None
    kg_masa_grasa: Optional[float] = None
    kg_masa_libre_grasa: Optional[float] = None
    exceso_grasa_kg: Optional[float] = None
    tmb_kcal: Optional[float] = None
    get_kcal: Optional[float] = None
    pam_mmhg: Optional[float] = None
    fc_max: Optional[int] = None
    clasificacion_imc: str = ""
    clasificacion_icc: str = ""
    clasificacion_ica: str = ""
    clasificacion_grasa: str = ""
    recomendaciones: str = ""

