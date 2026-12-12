from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field


class PliegueEntrada(BaseModel):
    sitio: str
    valor_mm: float


class EvaluacionEntrada(BaseModel):
    evaluado_id: Optional[int] = None
    confirmar_duplicado: bool = False
    rut_id: str = ""
    nombre_completo: str = ""
    fecha_nacimiento: Optional[date] = None
    fecha_evaluacion: Optional[date] = None
    sexo: Literal["M", "F"] = "M"
    edad: Optional[int] = None
    peso_kg: Optional[float] = None
    estatura_cm: Optional[float] = None
    talla_m: Optional[float] = None
    perimetro_cintura_cm: Optional[float] = None
    perimetro_cadera_cm: Optional[float] = None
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
    objetivos: list[str] = Field(default_factory=list)
    pliegues: list[PliegueEntrada] = Field(default_factory=list)
    ecuacion: str = "faulkner"
    observaciones: str = ""
    motivo_consulta: str = ""
    antecedentes_morbidos: str = ""
    medicamentos: str = ""
    lesiones_cirugias: str = ""
    alergias: str = ""
    habitos: str = ""
    tabaquismo: Literal["", "nunca", "exfumador", "fumador"] = ""
    cigarrillos_dia: Optional[float] = None
    anios_fumando: Optional[float] = None


class ConfiguracionEntrada(BaseModel):
    nombre_profesional: str = ""
    titulo_rol: str = ""
    ecuacion_defecto: str = "faulkner"
    directorio_pdf: str = ""
