from typing import Optional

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


def _peso_referencia_proteina(resultado: ResultadoCalculo) -> tuple[Optional[float], bool]:
    """Devuelve (peso_ref_kg, es_sobre_masa_magra)."""
    peso_total: Optional[float] = None
    if resultado.kg_masa_grasa is not None and resultado.kg_masa_libre_grasa is not None:
        peso_total = resultado.kg_masa_grasa + resultado.kg_masa_libre_grasa
    elif resultado.peso_kg and resultado.peso_kg > 0:
        peso_total = resultado.peso_kg

    if resultado.clasificacion_imc == "Obesidad" and resultado.kg_masa_libre_grasa:
        return resultado.kg_masa_libre_grasa, True
    return peso_total, False


def _texto_proteina(resultado: ResultadoCalculo, min_g: float, max_g: float) -> str:
    peso_ref, es_magra = _peso_referencia_proteina(resultado)
    unidad = "kg de masa libre de grasa" if es_magra else "kg de peso"
    base = f"{min_g:g}–{max_g:g} g/{unidad}"
    if peso_ref and peso_ref > 0:
        g_min = round(peso_ref * min_g)
        g_max = round(peso_ref * max_g)
        return f"{base} ({g_min}–{g_max} g/día)"
    return base


def _bloque_objetivo(clave: str, resultado: ResultadoCalculo) -> str:
    get = round(resultado.get_kcal)
    es_sedentario = resultado.nivel_actividad in ("sedentario", "ligero")
    riesgo_central = (
        resultado.clasificacion_ica == "Riesgo elevado"
        or resultado.clasificacion_imc == "Obesidad"
    )

    z2 = _zona_texto(resultado, 1, "Zona 2 (60–70 % de FC reserva, ritmo conversacional)")
    z3 = _zona_texto(resultado, 2, "Zona 3 (70–80 % de FC reserva, ritmo continuo exigente)")
    z4 = _zona_texto(resultado, 3, "Zona 4 (80–90 % de FC reserva, intervalos cortos)")

    if clave == "bajar_grasa":
        if resultado.clasificacion_imc == "Bajo peso":
            prot = _texto_proteina(resultado, 1.6, 2.0)
            return (
                f"Objetivo · Bajar porcentaje de grasa (ajuste clínico): dado que el IMC actual indica Bajo peso, "
                f"se desaconseja restringir calorías. Priorizar ingesta normocalórica ({get} kcal/día) con {prot} "
                f"de proteína y entrenamiento de fuerza para ganar tono muscular sin perder peso."
            )
        deficit = 500 if riesgo_central else 400
        kcal_obj = max(1200, get - deficit)
        prot = _texto_proteina(resultado, 1.8, 2.2)
        exceso = (
            f" (estimación de {resultado.exceso_grasa_kg} kg sobre el umbral saludable)"
            if resultado.exceso_grasa_kg and resultado.exceso_grasa_kg > 0
            else ""
        )
        cardio_txt = (
            f"comenzar progresivamente con 3 caminatas o bici suave de 30–40 min/semana en {z2} hasta alcanzar 150–200 min"
            if es_sedentario
            else f"sostener 150–210 min semanales de cardio en {z2}"
        )
        return (
            f"Objetivo · Bajar porcentaje de grasa{exceso}: apuntar a un déficit moderado cercano a {kcal_obj} kcal/día "
            f"(sobre un GET de {get} kcal), asegurar {prot} de proteína para preservar masa magra, "
            f"entrenar fuerza 3 veces por semana y {cardio_txt}."
        )

    if clave == "ganar_musculatura":
        prot = _texto_proteina(resultado, 1.6, 2.2)
        if riesgo_central:
            kcal_rec = max(1400, get - 150)
            return (
                f"Objetivo · Ganar musculatura (con ajuste clínico por adiposidad central): dado que el IMC/ICA actual "
                f"muestra riesgo elevado, conviene iniciar con recomposición en {kcal_rec}–{get} kcal/día y {prot} "
                f"de proteína antes de aplicar superávit calórico, priorizando fuerza progresiva 3–4 días/semana y {z2}."
            )
        kcal_obj = get + 250
        return (
            f"Objetivo · Ganar musculatura (hipertrofia): trabajar en un superávit controlado alrededor de {kcal_obj} kcal/día "
            f"con {prot} de proteína, priorizando sobrecarga progresiva de 10 a 20 series semanales "
            f"por grupo muscular y 2 sesiones suaves de 20–30 min en {z2} para favorecer la recuperación."
        )

    if clave == "aumentar_fuerza":
        prot = _texto_proteina(resultado, 1.6, 2.0)
        return (
            f"Objetivo · Aumentar fuerza máxima: estructurar bloques en rangos de 3 a 6 repeticiones con cargas altas "
            f"(75–90 % 1RM) en ejercicios multiarticulares (sentadilla, press, tracciones y bisagra de cadera) con "
            f"descansos completos de 2 a 4 minutos. Mantener ingesta en torno a {get} kcal/día con {prot} de proteína "
            f"y limitar el cardio intenso, usando caminatas o bici suave en {z2}."
        )

    if clave == "mayor_resistencia":
        prot = _texto_proteina(resultado, 1.4, 1.8)
        if es_sedentario:
            return (
                f"Objetivo · Mayor resistencia cardiorrespiratoria (progresión inicial): construir primero base aeróbica "
                f"acumulando 3 a 4 sesiones semanales de 30–45 min en {z2} durante las primeras 4–6 semanas antes de "
                f"incorporar cambios de ritmo en {z3}, manteniendo {get} kcal/día y {prot} de proteína."
            )
        return (
            f"Objetivo · Mayor resistencia cardiorrespiratoria: aplicar una distribución polarizada (80 % del volumen "
            f"semanal en {z2} para eficiencia mitocondrial y 20 % en {z3} o intervalos en {z4}), asegurando {prot} "
            f"de proteína y carbohidratos suficientes alrededor de las sesiones exigentes ({get} kcal/día)."
        )

    if clave == "recomposicion":
        kcal_obj = max(1300, get - 150)
        prot = _texto_proteina(resultado, 1.8, 2.2)
        return (
            f"Objetivo · Recomposición corporal: sostener una ingesta cercana al mantenimiento ({kcal_obj}–{get} kcal/día) "
            f"con aporte proteico alto de {prot}, entrenar fuerza 3–4 veces/semana con progresión de cargas "
            f"y complementar con 2 a 3 bloques semanales de 30 min de cardio moderado en {z2}."
        )

    if clave == "salud_general":
        prot = _texto_proteina(resultado, 1.2, 1.6)
        return (
            f"Objetivo · Salud metabólica y bienestar: combinar al menos 150 minutos semanales de actividad aeróbica "
            f"en {z2} con 2 sesiones de fortalecimiento muscular global, priorizando {prot} de proteína, "
            f"alimentos mínimamente procesados, fibra diaria y reducción gradual del perímetro de cintura (meta ICA < 0.50)."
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