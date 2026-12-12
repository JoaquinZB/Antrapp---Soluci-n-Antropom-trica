from datetime import date
from typing import Any, Mapping

from .catalogos import (
    CONTORNOS_OPCIONALES,
    LADOS,
    RANGO_EDAD,
    RANGOS,
    SITIOS_PLIEGUE,
    campo_lado,
)

ETIQUETAS = {
    "peso_kg": "Peso (kg)",
    "estatura_cm": "Estatura (cm)",
    "talla_m": "Talla (m)",
    "perimetro_cintura_cm": "Perímetro de cintura (cm)",
    "perimetro_cadera_cm": "Perímetro de cadera (cm)",
    "fc_reposo": "Frecuencia cardíaca en reposo (lpm)",
    "pas_mmhg": "Presión sistólica PAS (mmHg)",
    "pad_mmhg": "Presión diastólica PAD (mmHg)",
    "pliegue_mm": "Pliegue",
    "cigarrillos_dia": "Cigarrillos al día",
    "anios_fumando": "Años fumando",
}

CAMPOS_CONTORNOS: list[str] = []
for _c in CONTORNOS_OPCIONALES:
    CAMPOS_CONTORNOS.append(_c["campo"])
    ETIQUETAS[_c["campo"]] = f"Contorno de {_c['nombre'].lower()} (cm)"
    if _c["bilateral"]:
        for _lado, _nombre_lado in LADOS:
            _campo = campo_lado(_c["campo"], _lado)
            CAMPOS_CONTORNOS.append(_campo)
            ETIQUETAS[_campo] = f"Contorno de {_c['nombre'].lower()}, lado {_nombre_lado.lower()} (cm)"


def _alerta(campo: str, valor: Any, mensaje: str) -> dict:
    return {"campo": campo, "valor": valor, "mensaje": mensaje}


def _validar_numero_en_rango(
    campo: str, valor: Any, minimo: float, maximo: float, alertas: list[dict]
) -> None:
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        alertas.append(_alerta(campo, valor, f"{ETIQUETAS[campo]} debe ser numérico."))
        return
    if numero != numero:
        alertas.append(_alerta(campo, valor, f"{ETIQUETAS[campo]} no es un número válido."))
    elif numero <= 0:
        alertas.append(_alerta(campo, valor, f"{ETIQUETAS[campo]} debe ser mayor que cero."))
    elif not (minimo <= numero <= maximo):
        alertas.append(
            _alerta(
                campo,
                valor,
                f"{ETIQUETAS[campo]} fuera de rango biológico ({minimo}–{maximo}).",
            )
        )


def validar(datos: Mapping[str, Any], pliegues: Mapping[str, float]) -> list[dict]:
    alertas: list[dict] = []

    obligatorios = ("peso_kg", "perimetro_cintura_cm", "perimetro_cadera_cm")
    for campo in obligatorios:
        minimo, maximo = RANGOS[campo]
        valor = datos.get(campo)
        if valor is None:
            alertas.append(_alerta(campo, valor, f"{ETIQUETAS[campo]} es obligatorio."))
            continue
        _validar_numero_en_rango(campo, valor, minimo, maximo, alertas)

    opcionales = (*CAMPOS_CONTORNOS, "fc_reposo", "pas_mmhg", "pad_mmhg", "cigarrillos_dia", "anios_fumando")
    for campo in opcionales:
        valor = datos.get(campo)
        if valor is None:
            continue
        minimo, maximo = RANGOS[campo]
        _validar_numero_en_rango(campo, valor, minimo, maximo, alertas)

    pas = datos.get("pas_mmhg")
    pad = datos.get("pad_mmhg")
    if pas is not None and pad is not None:
        try:
            if float(pad) >= float(pas):
                alertas.append(
                    _alerta("pad_mmhg", pad, "La presión diastólica (PAD) debe ser menor que la sistólica (PAS).")
                )
        except (TypeError, ValueError):
            pass

    estatura_cm = datos.get("estatura_cm")
    talla_m = datos.get("talla_m")
    if estatura_cm is not None:
        minimo, maximo = RANGOS["estatura_cm"]
        _validar_numero_en_rango("estatura_cm", estatura_cm, minimo, maximo, alertas)
    elif talla_m is not None:
        minimo, maximo = RANGOS["talla_m"]
        _validar_numero_en_rango("talla_m", talla_m, minimo, maximo, alertas)
    else:
        alertas.append(_alerta("estatura_cm", None, "Estatura (cm) es obligatoria."))

    for sitio, valor in pliegues.items():
        if sitio not in SITIOS_PLIEGUE:
            alertas.append(_alerta(f"pliegue.{sitio}", valor, "Se recibió un sitio de pliegue desconocido."))
            continue
        minimo, maximo = RANGOS["pliegue_mm"]
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            alertas.append(
                _alerta(f"pliegue.{sitio}", valor, f"El pliegue {sitio} debe ser numérico.")
            )
            continue
        if numero <= 0:
            alertas.append(
                _alerta(f"pliegue.{sitio}", valor, f"El pliegue {sitio} debe ser mayor que cero.")
            )
        elif not (minimo <= numero <= maximo):
            alertas.append(
                _alerta(
                    f"pliegue.{sitio}",
                    valor,
                    f"El pliegue {sitio} queda fuera de {minimo}–{maximo} mm.",
                )
            )

    nacimiento = datos.get("fecha_nacimiento")
    evaluacion = datos.get("fecha_evaluacion") or date.today()
    if evaluacion > date.today():
        alertas.append(
            _alerta("fecha_evaluacion", str(evaluacion), "La fecha de evaluación no puede ser futura.")
        )
    if nacimiento is not None and nacimiento > evaluacion:
        alertas.append(
            _alerta(
                "fecha_nacimiento",
                str(nacimiento),
                "La fecha de nacimiento no puede ser posterior a la evaluación.",
            )
        )
        return alertas

    edad = datos.get("edad")
    anios_fumando = datos.get("anios_fumando")
    if edad is not None and anios_fumando is not None and anios_fumando > edad:
        alertas.append(
            _alerta("anios_fumando", anios_fumando, "Los años fumando no pueden superar la edad.")
        )
    if edad is not None:
        try:
            if not (RANGO_EDAD[0] <= int(edad) <= RANGO_EDAD[1]):
                alertas.append(
                    _alerta(
                        "edad",
                        edad,
                        f"La edad debe estar entre {RANGO_EDAD[0]} y {RANGO_EDAD[1]} años.",
                    )
                )
        except (TypeError, ValueError):
            alertas.append(_alerta("edad", edad, "La edad debe ser numérica."))

    return alertas