from typing import Any

SITIOS_PLIEGUE: dict[str, dict[str, str]] = {
    "tricipital": {
        "nombre": "Tricipital",
        "zona": "Brazo",
        "ejemplo": "Ej: 12.5 · Rango: 1–80 mm",
        "indicacion": "Pliegue vertical en la cara posterior del brazo, punto medio entre acromion y olécranon.",
    },
    "subescapular": {
        "nombre": "Subescapular",
        "zona": "Espalda",
        "ejemplo": "Ej: 15.0 · Rango: 1–80 mm",
        "indicacion": "Pliegue oblicuo descendente bajo el ángulo inferior de la escápula.",
    },
    "suprailiaco": {
        "nombre": "Suprailíaco",
        "zona": "Tronco",
        "ejemplo": "Ej: 18.0 · Rango: 1–80 mm",
        "indicacion": "Pliegue oblicuo sobre la cresta ilíaca, en la línea axilar media.",
    },
    "abdominal": {
        "nombre": "Abdominal",
        "zona": "Tronco",
        "ejemplo": "Ej: 20.0 · Rango: 1–80 mm",
        "indicacion": "Pliegue vertical a 5 cm del ombligo, sobre el lado derecho.",
    },
    "biceps": {
        "nombre": "Bíceps",
        "zona": "Brazo",
        "ejemplo": "Ej: 8.5 · Rango: 1–80 mm",
        "indicacion": "Pliegue vertical en la cara anterior del brazo, a la altura del punto medio.",
    },
    "pectoral": {
        "nombre": "Pectoral",
        "zona": "Tronco",
        "ejemplo": "Ej: 11.0 · Rango: 1–80 mm",
        "indicacion": "Pliegue diagonal entre el pliegue axilar anterior y el pezón (o a 1/3 en mujeres).",
    },
    "cresta_iliaca": {
        "nombre": "Cresta ilíaca",
        "zona": "Tronco",
        "ejemplo": "Ej: 17.0 · Rango: 1–80 mm",
        "indicacion": "Pliegue sobre la cresta ilíaca en la línea axilar media (sitio ISAK).",
    },
    "muslo_medio": {
        "nombre": "Muslo medio",
        "zona": "Pierna",
        "ejemplo": "Ej: 16.5 · Rango: 1–80 mm",
        "indicacion": "Pliegue vertical en la cara anterior del muslo, a la altura del punto medio.",
    },
    "pantorrilla": {
        "nombre": "Pantorrilla",
        "zona": "Pierna",
        "ejemplo": "Ej: 13.0 · Rango: 1–80 mm",
        "indicacion": "Pliegue vertical en la cara medial de la pantorrilla, a máxima circunferencia.",
    },
}

CONTORNOS_OPCIONALES: tuple[dict[str, Any], ...] = (
    {"campo": "perimetro_cuello_cm", "nombre": "Cuello", "ejemplo": "38.0", "bilateral": False},
    {"campo": "perimetro_torax_cm", "nombre": "Tórax / Pecho", "ejemplo": "102.0", "bilateral": False},
    {"campo": "perimetro_brazo_cm", "nombre": "Brazo relajado", "ejemplo": "34.5", "bilateral": True},
    {"campo": "perimetro_brazo_contraido_cm", "nombre": "Brazo contraído", "ejemplo": "37.0", "bilateral": True},
    {"campo": "perimetro_antebrazo_cm", "nombre": "Antebrazo", "ejemplo": "28.5", "bilateral": True},
    {"campo": "perimetro_muslo_medio_cm", "nombre": "Muslo medio", "ejemplo": "56.0", "bilateral": True},
    {"campo": "perimetro_muslo_max_cm", "nombre": "Muslo máximo", "ejemplo": "60.0", "bilateral": True},
    {"campo": "perimetro_pantorrilla_cm", "nombre": "Pantorrilla", "ejemplo": "38.5", "bilateral": True},
)

LADOS: tuple[tuple[str, str], ...] = (("izq", "Izquierdo"), ("der", "Derecho"))


def campo_lado(campo: str, lado: str) -> str:
    """perimetro_brazo_cm + izq -> perimetro_brazo_izq_cm"""
    return f"{campo.removesuffix('_cm')}_{lado}_cm"


ANAMNESIS_CAMPOS: tuple[dict[str, str], ...] = (
    {"campo": "motivo_consulta", "nombre": "Motivo de consulta", "ejemplo": "Ej: control de composición corporal, dolor lumbar"},
    {"campo": "antecedentes_morbidos", "nombre": "Antecedentes mórbidos", "ejemplo": "Ej: hipertensión, diabetes, asma"},
    {"campo": "medicamentos", "nombre": "Medicamentos", "ejemplo": "Ej: losartán 50 mg/día"},
    {"campo": "lesiones_cirugias", "nombre": "Lesiones y cirugías", "ejemplo": "Ej: reconstrucción LCA derecha, 2021"},
    {"campo": "alergias", "nombre": "Alergias", "ejemplo": "Ej: penicilina, látex"},
    {"campo": "habitos", "nombre": "Hábitos", "ejemplo": "Ej: alcohol ocasional, duerme 7 h"},
)

TABAQUISMO: dict[str, str] = {
    "": "No informado",
    "nunca": "Nunca ha fumado",
    "exfumador": "Exfumador",
    "fumador": "Fumador actual",
}

FAULKNER_SITIOS = ("tricipital", "subescapular", "suprailiaco", "abdominal")
DW_SITIOS = ("biceps", "tricipital", "subescapular", "suprailiaco")
SLAUGHTER_SITIOS = ("tricipital", "pantorrilla")
YUHASZ_SITIOS = ("tricipital", "subescapular", "suprailiaco", "abdominal", "muslo_medio", "pantorrilla")
JP3_SITIOS_M = ("pectoral", "abdominal", "muslo_medio")
JP3_SITIOS_F = ("tricipital", "suprailiaco", "muslo_medio")

ECUACIONES: dict[str, dict] = {
    "faulkner": {
        "nombre": "Faulkner (tricipital, subescapular, suprailíaco, abdominal)",
        "poblacion": "Personas físicamente activas, fitness y deportistas",
        "descripcion": (
            "Ideal cuando el evaluado entrena de forma regular (actividad moderada, intensa o atleta). "
            "Usa 4 pliegues del tronco y brazo sin depender de edad ni logaritmos, evitando subestimar "
            "masa libre de grasa en sujetos activos."
        ),
        "sitios": FAULKNER_SITIOS,
    },
    "durnin_womersley": {
        "nombre": "Durnin-Womersley (bíceps, tricipital, subescapular, suprailíaco)",
        "poblacion": "Población general, sedentaria o actividad ligera (17 a 72 años)",
        "descripcion": (
            "Recomendada como primera opción en población general, personas sedentarias o con sobrepeso/obesidad. "
            "Calcula la densidad corporal ajustando coeficientes por sexo y rango etario (convertida luego con Siri)."
        ),
        "sitios": DW_SITIOS,
    },
    "slaughter": {
        "nombre": "Slaughter (tricipital, pantorrilla)",
        "poblacion": "Niños y adolescentes (6 a 17 años)",
        "descripcion": (
            "Específica para población infanto-juvenil diferenciada por sexo. Evita la sobrestimación "
            "del porcentaje graso que ocurre al aplicar ecuaciones de adultos en menores en crecimiento."
        ),
        "sitios": SLAUGHTER_SITIOS,
    },
    "jackson_pollock_3": {
        "nombre": "Jackson-Pollock 3 pliegues (H: pectoral, abdominal, muslo | M: tricipital, suprailíaco, muslo)",
        "poblacion": "Adultos en entrenamiento y gimnasios (18 a 61 años)",
        "descripcion": (
            "Estándar de 3 sitios muy usado en fitness y control físico. Cambia automáticamente los 3 pliegues "
            "según el sexo seleccionado y combina densidad corporal por edad con la ecuación de Siri."
        ),
        "sitios": JP3_SITIOS_M,
        "sitios_por_sexo": {"M": JP3_SITIOS_M, "F": JP3_SITIOS_F},
    },
    "yuhasz": {
        "nombre": "Yuhasz (tricipital, subescapular, suprailíaco, abdominal, muslo medio, pantorrilla)",
        "poblacion": "Deportistas y atletas de rendimiento (perfil ISAK)",
        "descripcion": (
            "Integra 6 pliegues de tren superior e inferior (estándar ISAK), entregando una lectura más completa "
            "de la distribución adiposa subcutánea en deportistas."
        ),
        "sitios": YUHASZ_SITIOS,
    },
    "auto": {
        "nombre": "Automática (según pliegues ingresados)",
        "poblacion": "Uso general",
        "descripcion": "Usa Durnin-Womersley si se midió el bíceps y hay edad; de lo contrario aplica Faulkner.",
        "sitios": (),
    },
}

NIVELES_ACTIVIDAD: dict[str, dict] = {
    "sedentario": {"nombre": "Sedentario (poco o nada de ejercicio)", "factor": 1.20},
    "ligero": {"nombre": "Ligero (1 a 3 días por semana)", "factor": 1.375},
    "moderado": {"nombre": "Moderado (3 a 5 días por semana)", "factor": 1.55},
    "intenso": {"nombre": "Intenso (6 a 7 días por semana)", "factor": 1.725},
    "atleta": {"nombre": "Muy intenso / doble jornada", "factor": 1.90},
}

OBJETIVOS_ENTRENAMIENTO: dict[str, dict[str, str]] = {
    "bajar_grasa": {
        "nombre": "Bajar porcentaje de grasa",
        "detalle": (
            "Déficit calórico moderado (-400 a -500 kcal/día sobre el GET), proteína alta (1.8–2.2 g/kg) "
            "para proteger masa muscular y cardio aeróbico sostenible en Zona 2. No recomendado si existe bajo peso."
        ),
    },
    "ganar_musculatura": {
        "nombre": "Ganar musculatura (hipertrofia)",
        "detalle": (
            "Superávit calórico controlado (+250 kcal/día), 1.6–2.2 g/kg de proteína y sobrecarga progresiva "
            "en fuerza. Si hay obesidad o cintura elevada, conviene priorizar recomposición primero."
        ),
    },
    "aumentar_fuerza": {
        "nombre": "Aumentar fuerza máxima",
        "detalle": (
            "Bloques de 3–6 repeticiones con cargas altas (75–90 % 1RM) en multiarticulares, descansos largos "
            "(2–4 min) e ingesta normocalórica para sostener el rendimiento del sistema nervioso central."
        ),
    },
    "mayor_resistencia": {
        "nombre": "Mayor resistencia cardiorrespiratoria",
        "detalle": (
            "Distribución polarizada: 80 % del volumen semanal en Zona 2 (base aeróbica) y 20 % en Zona 3/4, "
            "con disponibilidad adecuada de carbohidratos alrededor de sesiones prolongadas."
        ),
    },
    "recomposicion": {
        "nombre": "Recomposición corporal",
        "detalle": (
            "Ingesta cercana al mantenimiento (-150 a 0 kcal/día) con aporte proteico alto (1.8–2.2 g/kg) "
            "y entrenamiento de fuerza. Ideal para principiantes, personas retomando o con sobrepeso leve."
        ),
    },
    "salud_general": {
        "nombre": "Salud metabólica y bienestar",
        "detalle": (
            "Reducir perímetro abdominal y riesgo cardiometabólico combinando ≥150 min/semana de actividad "
            "aeróbica moderada, 2 sesiones de fuerza funcional, higiene del sueño y alimentación natural."
        ),
    },
}

RANGOS: dict[str, tuple[float, float]] = {
    "peso_kg": (20.0, 250.0),
    "estatura_cm": (100.0, 230.0),
    "talla_m": (1.00, 2.30),
    "perimetro_cintura_cm": (40.0, 180.0),
    "perimetro_cadera_cm": (50.0, 190.0),
    "perimetro_cuello_cm": (20.0, 65.0),
    "perimetro_torax_cm": (55.0, 170.0),
    "perimetro_brazo_cm": (14.0, 65.0),
    "perimetro_brazo_contraido_cm": (15.0, 70.0),
    "perimetro_antebrazo_cm": (14.0, 50.0),
    "perimetro_muslo_medio_cm": (30.0, 95.0),
    "perimetro_muslo_max_cm": (32.0, 100.0),
    "perimetro_pantorrilla_cm": (20.0, 65.0),
    "fc_reposo": (35.0, 130.0),
    "pas_mmhg": (70.0, 240.0),
    "pad_mmhg": (40.0, 140.0),
    "pliegue_mm": (1.0, 80.0),
    "cigarrillos_dia": (0.1, 100.0),
    "anios_fumando": (0.1, 90.0),
}

for _contorno in CONTORNOS_OPCIONALES:
    _minimo, _maximo = RANGOS[_contorno["campo"]]
    _contorno["minimo"], _contorno["maximo"] = _minimo, _maximo
    if _contorno["bilateral"]:
        for _lado, _ in LADOS:
            RANGOS[campo_lado(_contorno["campo"], _lado)] = (_minimo, _maximo)

RANGO_EDAD = (6, 100)

IMC_CORTES = (
    (18.5, "Bajo peso"),
    (25.0, "Rango normal"),
    (30.0, "Sobrepeso"),
    (float("inf"), "Obesidad"),
)

ICC_UMBRAL = {"M": 0.90, "F": 0.85}

ICA_CORTES = (
    (0.50, "Riesgo bajo"),
    (0.60, "Riesgo moderado"),
    (float("inf"), "Riesgo elevado"),
)

GRASA_OBJETIVO_MAX = {"M": 18.0, "F": 25.0}

GRASA_REFERENCIA = {
    "M": (
        (6.0, "Esencial"),
        (14.0, "Atlético"),
        (18.0, "Aceptable"),
        (25.0, "Elevado"),
        (float("inf"), "Muy elevado"),
    ),
    "F": (
        (14.0, "Esencial"),
        (21.0, "Atlético"),
        (25.0, "Aceptable"),
        (32.0, "Elevado"),
        (float("inf"), "Muy elevado"),
    ),
}