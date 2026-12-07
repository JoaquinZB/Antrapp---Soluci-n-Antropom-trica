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

FAULKNER_SITIOS = ("tricipital", "subescapular", "suprailiaco", "abdominal")
DW_SITIOS = ("biceps", "tricipital", "subescapular", "suprailiaco")
SLAUGHTER_SITIOS = ("tricipital", "pantorrilla")
YUHASZ_SITIOS = ("tricipital", "subescapular", "suprailiaco", "abdominal", "muslo_medio", "pantorrilla")
JP3_SITIOS_M = ("pectoral", "abdominal", "muslo_medio")
JP3_SITIOS_F = ("tricipital", "suprailiaco", "muslo_medio")

ECUACIONES: dict[str, dict] = {
    "faulkner": {
        "nombre": "Faulkner (tricipital, subescapular, suprailíaco, abdominal)",
        "poblacion": "Adultos activos, fitness y deportistas",
        "descripcion": (
            "Fórmula clásica de 4 pliegues del tronco y brazo. No depende de la edad ni de logaritmos, "
            "lo que la hace muy estable, rápida y recomendada por defecto para controles periódicos."
        ),
        "sitios": FAULKNER_SITIOS,
    },
    "durnin_womersley": {
        "nombre": "Durnin-Womersley (bíceps, tricipital, subescapular, suprailíaco)",
        "poblacion": "Población general adulta (17 a 72 años)",
        "descripcion": (
            "Calcula la densidad corporal ajustando coeficientes por sexo y rango de edad (convertida a % de grasa "
            "mediante Siri). Muy utilizada en evaluación clínica y nutricional general."
        ),
        "sitios": DW_SITIOS,
    },
    "slaughter": {
        "nombre": "Slaughter (tricipital, pantorrilla)",
        "poblacion": "Niños y adolescentes (6 a 17 años)",
        "descripcion": (
            "Diseñada específicamente para población infanto-juvenil diferenciada por sexo. Evita sobrestimar "
            "el porcentaje graso que ocurre al aplicar fórmulas de adultos en menores en crecimiento."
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
        "detalle": "Déficit calórico controlado y gasto aeróbico sostenible.",
    },
    "ganar_musculatura": {
        "nombre": "Ganar musculatura (hipertrofia)",
        "detalle": "Superávit ligero o normocalórico alto en proteína y tensión mecánica.",
    },
    "aumentar_fuerza": {
        "nombre": "Aumentar fuerza máxima",
        "detalle": "Progresión en básicos multiarticulares, cargas altas y recuperación completa.",
    },
    "mayor_resistencia": {
        "nombre": "Mayor resistencia cardiorrespiratoria",
        "detalle": "Base aeróbica en Zona 2 combinada con intervalos de umbral.",
    },
    "recomposicion": {
        "nombre": "Recomposición corporal",
        "detalle": "Perder tejido adiposo manteniendo o subiendo masa libre de grasa.",
    },
    "salud_general": {
        "nombre": "Salud metabólica y bienestar",
        "detalle": "Control de perímetro abdominal, movilidad y constancia semanal.",
    },
}

RANGOS: dict[str, tuple[float, float]] = {
    "peso_kg": (20.0, 250.0),
    "estatura_cm": (100.0, 230.0),
    "talla_m": (1.00, 2.30),
    "perimetro_cintura_cm": (40.0, 180.0),
    "perimetro_cadera_cm": (50.0, 190.0),
    "perimetro_brazo_cm": (14.0, 65.0),
    "fc_reposo": (35.0, 130.0),
    "pas_mmhg": (70.0, 240.0),
    "pad_mmhg": (40.0, 140.0),
    "pliegue_mm": (1.0, 80.0),
}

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