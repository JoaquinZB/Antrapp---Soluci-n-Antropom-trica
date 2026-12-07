from .ecuaciones import ResultadoCalculo

MENSAJES_IMC = {
    "Bajo peso": (
        "Tu índice de masa corporal está por debajo del rango de referencia. "
        "Un acompañamiento nutricional ayuda a recuperar masa de forma saludable."
    ),
    "Rango normal": (
        "Tu índice de masa corporal está dentro del rango de referencia. "
        "Mantener la constancia en el entrenamiento y la alimentación sostiene este resultado."
    ),
    "Sobrepeso": (
        "Tu índice de masa corporal está por sobre el rango de referencia. "
        "Combinar actividad física regular con una alimentación ordenada es el camino más sostenible."
    ),
    "Obesidad": (
        "Tu índice de masa corporal se ubica en un rango elevado. "
        "Conviene una evaluación profesional integral para definir un plan gradual y seguro."
    ),
}

MENSAJES_ICA = {
    "Riesgo bajo": (
        "Tu índice cintura-estatura es menor a 0.50, indicador favorable de baja adiposidad visceral."
    ),
    "Riesgo moderado": (
        "Tu índice cintura-estatura está entre 0.50 y 0.59. Reducir algunos centímetros de cintura mejora "
        "directamente tu perfil cardiometabólico."
    ),
    "Riesgo elevado": (
        "Tu índice cintura-estatura es igual o superior a 0.60, lo que refleja acumulación adiposa central. "
        "Priorizar actividad aeróbica y déficit calórico moderado ayudará a disminuir perímetro abdominal."
    ),
}

MENSAJES_GRASA = {
    "Esencial": (
        "El porcentaje de grasa se sitúa en el rango esencial. "
        "Niveles demasiado bajos pueden afectar funciones hormonales y de recuperación."
    ),
    "Atlético": (
        "El porcentaje de grasa se ubica en un rango atlético: buena señal de composición corporal "
        "para el rendimiento y la salud."
    ),
    "Aceptable": (
        "El porcentaje de grasa está en un rango aceptable. "
        "Sostener el entrenamiento y el descanso mantiene esta composición en el tiempo."
    ),
    "Elevado": (
        "El porcentaje de grasa está por sobre el rango aceptable. "
        "Incrementar el gasto calórico diario y ordenar la alimentación produce mejoras medibles en pocas semanas."
    ),
    "Muy elevado": (
        "El porcentaje de grasa es elevado. Se recomienda un plan progresivo supervisado, "
        "con metas semanales pequeñas y medibles."
    ),
}

CIERRE = (
    "Este informe entrega información educativa sobre tu composición corporal. "
    "No constituye diagnóstico médico ni reemplaza la evaluación de un profesional de la salud."
)


def _zona_texto(resultado: ResultadoCalculo, indice: int, respaldo: str) -> str:
    if resultado.zonas_karvonen and len(resultado.zonas_karvonen) > indice:
        z = resultado.zonas_karvonen[indice]
        return f"{z['zona']} ({z['rango_lpm']})"
    return respaldo


def _bloque_objetivo(clave: str, resultado: ResultadoCalculo) -> str:
    get = round(resultado.get_kcal)
    z2 = _zona_texto(resultado, 1, "Zona 2 (60–70 % de FC reserva, ritmo conversacional)")
    z3 = _zona_texto(resultado, 2, "Zona 3 (70–80 % de FC reserva, ritmo continuo exigente)")
    z4 = _zona_texto(resultado, 3, "Zona 4 (80–90 % de FC reserva, intervalos cortos)")

    if clave == "bajar_grasa":
        kcal_obj = max(1200, get - 450)
        exceso = (
            f" (estimación de {resultado.exceso_grasa_kg} kg sobre el umbral saludable)"
            if resultado.exceso_grasa_kg and resultado.exceso_grasa_kg > 0
            else ""
        )
        return (
            f"En base a tu objetivo de bajar porcentaje de grasa{exceso}: apuntar a un déficit moderado cercano "
            f"a {kcal_obj} kcal/día (sobre un gasto estimado de {get} kcal), manteniendo entrenamiento de fuerza "
            f"3 a 4 veces por semana para proteger la masa magra y sumando 150–210 min semanales de cardio en {z2}."
        )

    if clave == "ganar_musculatura":
        kcal_obj = get + 250
        return (
            f"En base a tu objetivo de ganar musculatura (hipertrofia): trabajar en un superávit controlado "
            f"alrededor de {kcal_obj} kcal/día con 1.6 a 2.2 g de proteína por kg de peso, priorizando sobrecarga "
            f"progresiva de 10 a 20 series semanales por grupo muscular y 2 sesiones suaves de 20–30 min en {z2} "
            f"para favorecer la recuperación sin interferir con el crecimiento."
        )

    if clave == "aumentar_fuerza":
        return (
            f"En base a tu objetivo de aumentar fuerza máxima: estructurar bloques en rangos de 3 a 6 repeticiones "
            f"con cargas altas (75–90 % 1RM) en ejercicios multiarticulares y descansos completos de 2 a 4 minutos. "
            f"Mantener calorías al menos en mantenimiento ({get} kcal/día) y limitar el cardio intenso para no "
            f"comprometer el sistema nervioso central, usando caminatas o bici suave en {z2}."
        )

    if clave == "mayor_resistencia":
        return (
            f"En base a tu objetivo de mayor resistencia cardiorrespiratoria: aplicar una distribución polarizada "
            f"(80 % del volumen semanal en {z2} para construir base aeróbica y 20 % en {z3} o intervalos en {z4}), "
            f"asegurando suficiente ingesta de carbohidratos alrededor de las sesiones largas ({get} kcal/día)."
        )

    if clave == "recomposicion":
        kcal_obj = max(1300, get - 150)
        return (
            f"En base a tu objetivo de recomposición corporal: sostener una ingesta cercana al mantenimiento "
            f"({kcal_obj}–{get} kcal/día) con aporte proteico alto (1.8–2.2 g/kg), entrenar fuerza con progresión "
            f"de cargas y complementar con 2 a 3 bloques semanales de 30 min de cardio moderado en {z2}."
        )

    if clave == "salud_general":
        return (
            f"En base a tu objetivo de salud metabólica y bienestar: combinar al menos 150 minutos semanales de "
            f"actividad aeróbica en {z2} con 2 sesiones de fortalecimiento muscular, priorizando alimentos "
            f"mínimamente procesados, hidratación constante y control del perímetro de cintura."
        )

    return ""


def generar(resultado: ResultadoCalculo) -> list[str]:
    bloques: list[str] = []

    if resultado.objetivos:
        for obj in resultado.objetivos:
            texto = _bloque_objetivo(obj, resultado)
            if texto:
                bloques.append(texto)

    imc = MENSAJES_IMC.get(resultado.clasificacion_imc)
    if imc:
        bloques.append(f"Índice de masa corporal ({resultado.imc}): {imc}")

    ica = MENSAJES_ICA.get(resultado.clasificacion_ica)
    if ica:
        bloques.append(f"Índice cintura-estatura ({resultado.ica}): {ica}")

    if resultado.pct_masa_grasa is not None:
        grasa = MENSAJES_GRASA.get(resultado.clasificacion_grasa)
        if grasa:
            bloques.append(f"Porcentaje de grasa ({resultado.pct_masa_grasa}%): {grasa}")

    if resultado.zonas_karvonen and not resultado.objetivos:
        z2 = resultado.zonas_karvonen[1]
        z3 = resultado.zonas_karvonen[2]
        bloques.append(
            f"Prescripción cardiovascular (Karvonen, FC máx {resultado.fc_max} lpm): "
            f"prioriza {z2['zona']} ({z2['rango_lpm']}) para sesiones continuas de base aeróbica "
            f"y {z3['zona']} ({z3['rango_lpm']}) para trabajo de resistencia cardiovascular."
        )

    bloques.append(
        "Hábitos generales: mantén una hidratación constante, duerme entre 7 y 8 horas "
        "y registra tus controles cada 4 a 6 semanas para observar la evolución real."
    )
    bloques.append(CIERRE)
    return bloques


def texto_plano(bloques: list[str]) -> str:
    return "\n\n".join(bloques)