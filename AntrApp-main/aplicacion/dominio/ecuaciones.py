from dataclasses import dataclass, field
from datetime import date
from math import log10
from typing import Mapping, Optional

from .catalogos import (
    DW_SITIOS,
    ECUACIONES,
    FAULKNER_SITIOS,
    GRASA_OBJETIVO_MAX,
    GRASA_REFERENCIA,
    ICA_CORTES,
    ICC_UMBRAL,
    IMC_CORTES,
    NIVELES_ACTIVIDAD,
    RANGO_EDAD,
    SLAUGHTER_SITIOS,
    YUHASZ_SITIOS,
)

DW_COEFICIENTES: dict[str, tuple[tuple[int, int, float, float], ...]] = {
    "M": (
        (17, 19, 1.1620, 0.0630),
        (20, 29, 1.1631, 0.0632),
        (30, 39, 1.1422, 0.0544),
        (40, 49, 1.1620, 0.0700),
        (50, 200, 1.1715, 0.0779),
    ),
    "F": (
        (17, 19, 1.1549, 0.0678),
        (20, 29, 1.1599, 0.0717),
        (30, 39, 1.1423, 0.0632),
        (40, 49, 1.1333, 0.0612),
        (50, 200, 1.1339, 0.0645),
    ),
}


@dataclass
class ResultadoCalculo:
    formula_utilizada: str
    imc: float
    icc: float
    ica: float
    pct_masa_grasa: Optional[float]
    kg_masa_grasa: Optional[float]
    kg_masa_libre_grasa: Optional[float]
    exceso_grasa_kg: Optional[float]
    tmb_kcal: float
    get_kcal: float
    nivel_actividad: str
    gasto_por_nivel: dict[str, float]
    clasificacion_imc: str
    clasificacion_icc: str
    clasificacion_ica: str
    clasificacion_grasa: str
    peso_kg: float = 0.0
    pam_mmhg: Optional[float] = None
    clasificacion_pa: Optional[str] = None
    fc_max: Optional[int] = None
    fc_reserva: Optional[int] = None
    zonas_karvonen: list[dict] = field(default_factory=list)
    objetivos: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)


def sitios_para_ecuacion(ecuacion: str, sexo: str = "M") -> tuple[str, ...]:
    meta = ECUACIONES.get(ecuacion, ECUACIONES["faulkner"])
    if "sitios_por_sexo" in meta:
        return meta["sitios_por_sexo"].get(sexo.upper(), meta["sitios"])
    return meta["sitios"]


def edad_en_anios(nacimiento: Optional[date], referencia: Optional[date] = None) -> Optional[int]:
    if nacimiento is None:
        return None
    hoy = referencia or date.today()
    return hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


def calcular_imc(peso_kg: float, talla_m: float) -> float:
    return peso_kg / (talla_m ** 2)


def calcular_icc(cintura_cm: float, cadera_cm: float) -> float:
    return cintura_cm / cadera_cm


def calcular_ica(cintura_cm: float, talla_m: float) -> float:
    estatura_cm = talla_m * 100.0
    return cintura_cm / estatura_cm


def calcular_tmb(peso_kg: float, talla_m: float, edad: Optional[int], sexo: str) -> float:
    estatura_cm = talla_m * 100.0
    edad_ref = edad if edad is not None else 30
    base = (10.0 * peso_kg) + (6.25 * estatura_cm) - (5.0 * edad_ref)
    return base - 161.0 if sexo.upper() == "F" else base + 5.0


def calcular_karvonen(edad: Optional[int], fc_reposo: Optional[int]) -> tuple[Optional[int], Optional[int], list[dict]]:
    if edad is None or fc_reposo is None:
        return None, None, []
    fc_max = max(220 - int(edad), int(fc_reposo) + 20)
    fc_res = fc_max - int(fc_reposo)
    definiciones = (
        ("Zona 1 · Recuperación suave", 0.50, 0.60, "Calentamiento, descarga activa y retorno venoso"),
        ("Zona 2 · Base aeróbica / Quema grasa", 0.60, 0.70, "Oxidación lipídica, eficiencia mitocondrial y fondo"),
        ("Zona 3 · Resistencia aeróbica", 0.70, 0.80, "Capacidad cardiovascular sostenida y ritmo continuo"),
        ("Zona 4 · Umbral anaeróbico", 0.80, 0.90, "Tolerancia al lactato, potencia y series interválicas"),
    )
    zonas = []
    for nombre, p_min, p_max, foco in definiciones:
        lpm_min = round(fc_reposo + fc_res * p_min)
        lpm_max = round(fc_reposo + fc_res * p_max)
        zonas.append({
            "zona": nombre,
            "porcentaje": f"{int(p_min * 100)}–{int(p_max * 100)}%",
            "rango_lpm": f"{lpm_min}–{lpm_max} lpm",
            "min_lpm": lpm_min,
            "max_lpm": lpm_max,
            "foco": foco,
        })
    return fc_max, fc_res, zonas


def calcular_presion(pas: Optional[int], pad: Optional[int]) -> tuple[Optional[float], Optional[str]]:
    if pas is None or pad is None:
        return None, None
    pam = round(pad + (pas - pad) / 3.0, 1)
    if pas >= 140 or pad >= 90:
        estado = "Elevada (referencia ≥ 140/90 mmHg)"
    elif pas >= 130 or pad >= 85:
        estado = "Normal-alta"
    elif pas < 90 or pad < 60:
        estado = "Baja"
    else:
        estado = "Óptima / Normal"
    return pam, estado


def clasificar_pam(pam: Optional[float]) -> Optional[str]:
    """Referencia habitual en adultos: 70–100 mmHg."""
    if pam is None:
        return None
    if pam < 70:
        return "Baja (< 70 mmHg)"
    if pam <= 100:
        return "Rango habitual (70–100 mmHg)"
    return "Elevada (> 100 mmHg)"


def calcular_ipa(
    cigarrillos_dia: Optional[float], anios_fumando: Optional[float]
) -> tuple[Optional[float], Optional[str]]:
    """Índice paquetes/año = (cigarrillos al día × años fumando) / 20."""
    if cigarrillos_dia is None or anios_fumando is None:
        return None, None
    ipa = round(float(cigarrillos_dia) * float(anios_fumando) / 20.0, 1)
    if ipa < 10:
        estado = "Riesgo bajo (< 10)"
    elif ipa <= 20:
        estado = "Riesgo moderado (10–20)"
    elif ipa <= 40:
        estado = "Riesgo intenso (> 20 a 40)"
    else:
        estado = "Riesgo alto (> 40)"
    return ipa, estado


def siri(densidad: float) -> float:
    return (495.0 / densidad) - 450.0


def faulkner(pliegues: Mapping[str, float]) -> float:
    total = sum(pliegues[sitio] for sitio in FAULKNER_SITIOS)
    return total * 0.153 + 5.783


def _coeficientes_dw(edad: int, sexo: str) -> tuple[float, float, tuple[int, int]]:
    tabla = DW_COEFICIENTES.get(sexo.upper(), DW_COEFICIENTES["M"])
    for minimo, maximo, c, m in tabla:
        if minimo <= edad <= maximo:
            return c, m, (minimo, maximo)
    extremo = tabla[0] if edad < 17 else tabla[-1]
    return extremo[2], extremo[3], (extremo[0], extremo[1])


def durnin_womersley(pliegues: Mapping[str, float], edad: int, sexo: str) -> float:
    total = sum(pliegues[sitio] for sitio in DW_SITIOS)
    if total <= 0:
        raise ValueError("La suma de pliegues debe ser mayor que cero.")
    c, m, _ = _coeficientes_dw(edad, sexo)
    densidad = c - m * log10(total)
    return siri(densidad)


def slaughter(pliegues: Mapping[str, float], sexo: str) -> float:
    total = sum(pliegues[sitio] for sitio in SLAUGHTER_SITIOS)
    if sexo.upper() == "F":
        return 0.610 * total + 5.1
    return 0.735 * total + 1.0


def jackson_pollock_3(pliegues: Mapping[str, float], edad: int, sexo: str) -> float:
    sitios = sitios_para_ecuacion("jackson_pollock_3", sexo)
    suma = sum(pliegues[sitio] for sitio in sitios)
    if sexo.upper() == "F":
        densidad = (
            1.0994921
            - (0.0009929 * suma)
            + (0.0000023 * (suma ** 2))
            - (0.0001392 * edad)
        )
    else:
        densidad = (
            1.10938
            - (0.0008267 * suma)
            + (0.0000016 * (suma ** 2))
            - (0.0002574 * edad)
        )
    return siri(densidad)


def yuhasz(pliegues: Mapping[str, float], sexo: str) -> float:
    total = sum(pliegues[sitio] for sitio in YUHASZ_SITIOS)
    if sexo.upper() == "F":
        return 0.1548 * total + 3.580
    return 0.1051 * total + 2.585


def _requiere(ecuacion: str, pliegues: Mapping[str, float], sexo: str = "M") -> list[str]:
    return [sitio for sitio in sitios_para_ecuacion(ecuacion, sexo) if sitio not in pliegues]


def elegir_ecuacion(
    ecuacion: str, pliegues: Mapping[str, float], edad: Optional[int], sexo: str = "M"
) -> tuple[str, list[str]]:
    advertencias: list[str] = []
    if ecuacion not in ECUACIONES:
        advertencias.append(f"Ecuación '{ecuacion}' desconocida; se usa Faulkner por defecto.")
        ecuacion = "faulkner"

    if ecuacion == "auto":
        if not _requiere("durnin_womersley", pliegues, sexo) and edad is not None:
            return "durnin_womersley", advertencias
        if not _requiere("faulkner", pliegues, sexo):
            return "faulkner", advertencias
        faltantes = _requiere("faulkner", pliegues, sexo)
        return "ninguna", [f"Faltan pliegues para calcular: {', '.join(faltantes)}."]

    faltantes = _requiere(ecuacion, pliegues, sexo)
    if faltantes:
        return "ninguna", [
            f"Faltan pliegues para {ECUACIONES[ecuacion]['nombre']}: {', '.join(faltantes)}."
        ]
    if ecuacion in ("durnin_womersley", "jackson_pollock_3") and edad is None:
        return "ninguna", [
            f"{ECUACIONES[ecuacion]['nombre']} requiere la fecha de nacimiento para calcular la edad."
        ]
    if ecuacion == "slaughter" and edad is not None and not (6 <= edad <= 17):
        advertencias.append(
            f"Slaughter está calibrada para niños y adolescentes (6–17 años); edad actual: {edad} años."
        )
    return ecuacion, advertencias


def clasificar_imc(imc: float) -> str:
    for corte, etiqueta in IMC_CORTES:
        if imc < corte:
            return etiqueta
    return IMC_CORTES[-1][1]


def clasificar_icc(icc: float, sexo: str) -> str:
    umbral = ICC_UMBRAL.get(sexo.upper(), ICC_UMBRAL["M"])
    return "Riesgo elevado" if icc > umbral else "Rango esperado"


def clasificar_ica(ica: float) -> str:
    for corte, etiqueta in ICA_CORTES:
        if ica < corte:
            return etiqueta
    return ICA_CORTES[-1][1]


def clasificar_grasa(pct: float, sexo: str) -> str:
    tabla = GRASA_REFERENCIA.get(sexo.upper(), GRASA_REFERENCIA["M"])
    for corte, etiqueta in tabla:
        if pct < corte:
            return etiqueta
    return tabla[-1][1]


def calcular(
    *,
    peso_kg: float,
    talla_m: float,
    cintura_cm: float,
    cadera_cm: float,
    pliegues: Mapping[str, float],
    edad: Optional[int],
    sexo: str,
    ecuacion: str = "faulkner",
    nivel_actividad: str = "moderado",
    fc_reposo: Optional[int] = None,
    pas_mmhg: Optional[int] = None,
    pad_mmhg: Optional[int] = None,
    objetivos: Optional[list[str]] = None,
) -> ResultadoCalculo:
    advertencias: list[str] = []
    imc = calcular_imc(peso_kg, talla_m)
    icc = calcular_icc(cintura_cm, cadera_cm)
    ica = calcular_ica(cintura_cm, talla_m)

    if edad is not None and not (RANGO_EDAD[0] <= edad <= RANGO_EDAD[1]):
        advertencias.append(f"La edad ({edad}) queda fuera del rango de referencia {RANGO_EDAD}.")

    efectiva, avisos = elegir_ecuacion(ecuacion, pliegues, edad, sexo)
    advertencias.extend(avisos)

    pct: Optional[float] = None
    kg_grasa: Optional[float] = None
    kg_magra: Optional[float] = None
    exceso_grasa: Optional[float] = None

    if efectiva == "faulkner":
        pct = faulkner(pliegues)
    elif efectiva == "durnin_womersley":
        pct = durnin_womersley(pliegues, int(edad), sexo)
    elif efectiva == "slaughter":
        pct = slaughter(pliegues, sexo)
    elif efectiva == "jackson_pollock_3":
        pct = jackson_pollock_3(pliegues, int(edad), sexo)
    elif efectiva == "yuhasz":
        pct = yuhasz(pliegues, sexo)

    if pct is not None:
        pct = round(min(max(pct, 2.0), 60.0), 2)
        kg_grasa = round(peso_kg * pct / 100.0, 2)
        kg_magra = round(peso_kg - kg_grasa, 2)
        umbral_grasa = GRASA_OBJETIVO_MAX.get(sexo.upper(), 18.0)
        grasa_objetivo_kg = peso_kg * (umbral_grasa / 100.0)
        exceso_grasa = round(max(0.0, kg_grasa - grasa_objetivo_kg), 2)

    tmb = round(calcular_tmb(peso_kg, talla_m, edad, sexo))
    if edad is None:
        advertencias.append("Sin fecha de nacimiento, el TMB/GET usa 30 años como referencia estimada.")

    nivel_clave = nivel_actividad if nivel_actividad in NIVELES_ACTIVIDAD else "moderado"
    gasto_por_nivel = {
        clave: round(tmb * meta["factor"])
        for clave, meta in NIVELES_ACTIVIDAD.items()
    }
    get_kcal = gasto_por_nivel[nivel_clave]

    pam, clasif_pa = calcular_presion(pas_mmhg, pad_mmhg)
    fc_max, fc_res, zonas = calcular_karvonen(edad, fc_reposo)
    if fc_reposo is not None and edad is None:
        advertencias.append("Ingresa la fecha de nacimiento para calcular las zonas cardíacas de Karvonen.")

    clasif_imc = clasificar_imc(imc)
    clasif_icc = clasificar_icc(icc, sexo)
    clasif_ica = clasificar_ica(ica)
    objetivos_lista = list(objetivos or [])

    if "bajar_grasa" in objetivos_lista and "ganar_musculatura" in objetivos_lista:
        advertencias.append(
            "Se marcaron 'Bajar porcentaje de grasa' y 'Ganar musculatura' simultáneamente: "
            "considera seleccionar 'Recomposición corporal' para un enfoque calórico coherente."
        )

    if "bajar_grasa" in objetivos_lista and clasif_imc == "Bajo peso":
        advertencias.append(
            "Alerta clínica: el evaluado presenta Bajo peso (IMC < 18.5); un déficit calórico para bajar grasa "
            "está contraindicado. Prioriza soporte nutricional y ganancia de masa magra."
        )

    if "ganar_musculatura" in objetivos_lista and (clasif_imc == "Obesidad" or clasif_ica == "Riesgo elevado"):
        advertencias.append(
            "Criterio clínico: con IMC en rango de obesidad o ICA de riesgo elevado (≥ 0.60), conviene priorizar "
            "recomposición corporal o déficit moderado antes de iniciar un superávit calórico."
        )

    if nivel_clave in ("sedentario", "ligero") and efectiva == "faulkner":
        advertencias.append(
            "Nota metodológica: el evaluado reporta actividad sedentaria o ligera. Durnin-Womersley suele "
            "ajustar mejor la densidad corporal en población general que Faulkner (calibrada en sujetos activos)."
        )
    elif nivel_clave in ("intenso", "atleta") and efectiva == "durnin_womersley":
        advertencias.append(
            "Nota metodológica: en sujetos muy activos o atletas, Faulkner o Yuhasz suelen representar mejor "
            "la distribución subcutánea que Durnin-Womersley."
        )

    if pas_mmhg is not None and pad_mmhg is not None and (pas_mmhg >= 140 or pad_mmhg >= 90):
        advertencias.append(
            "Presión arterial elevada (≥ 140/90 mmHg): evitar maniobra de Valsalva en fuerza máxima y derivar "
            "a control médico antes de prescribir ejercicio de alta intensidad (Zona 4)."
        )

    return ResultadoCalculo(
        formula_utilizada=efectiva,
        imc=round(imc, 2),
        icc=round(icc, 3),
        ica=round(ica, 3),
        pct_masa_grasa=pct,
        kg_masa_grasa=kg_grasa,
        kg_masa_libre_grasa=kg_magra,
        exceso_grasa_kg=exceso_grasa,
        tmb_kcal=float(tmb),
        get_kcal=float(get_kcal),
        nivel_actividad=nivel_clave,
        gasto_por_nivel={k: float(v) for k, v in gasto_por_nivel.items()},
        clasificacion_imc=clasif_imc,
        clasificacion_icc=clasif_icc,
        clasificacion_ica=clasif_ica,
        clasificacion_grasa=clasificar_grasa(pct, sexo) if pct is not None else "Sin datos",
        peso_kg=round(peso_kg, 2),
        pam_mmhg=pam,
        clasificacion_pa=clasif_pa,
        fc_max=fc_max,
        fc_reserva=fc_res,
        zonas_karvonen=zonas,
        objetivos=objetivos_lista,
        advertencias=advertencias,
    )
