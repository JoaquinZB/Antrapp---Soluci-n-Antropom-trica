"""Compara los controles de una misma persona a lo largo del tiempo."""
from typing import Any, Callable, Optional

from sqlmodel import Session, select

from ..dominio.catalogos import (
    ANAMNESIS_CAMPOS,
    CONTORNOS_OPCIONALES,
    ECUACIONES,
    LADOS,
    NIVELES_ACTIVIDAD,
    OBJETIVOS_ENTRENAMIENTO,
    SITIOS_PLIEGUE,
    TABAQUISMO,
    campo_lado,
)
from ..dominio.ecuaciones import calcular_ipa
from ..modelos import Evaluacion, Pliegue, Resultado

# (clave, nombre, unidad, decimales)
_COMPOSICION = (
    ("peso_kg", "Peso", "kg", 1),
    ("imc", "IMC", "kg/m²", 1),
    ("pct_masa_grasa", "Masa grasa", "%", 1),
    ("kg_masa_grasa", "Masa grasa", "kg", 1),
    ("kg_masa_libre_grasa", "Masa libre de grasa", "kg", 1),
    ("tmb_kcal", "Metabolismo basal (TMB)", "kcal/día", 0),
    ("get_kcal", "Gasto energético total (GET)", "kcal/día", 0),
)
_CINTURA = (
    ("perimetro_cintura_cm", "Cintura", "cm", 1),
    ("perimetro_cadera_cm", "Cadera", "cm", 1),
    ("icc", "Índice cintura-cadera (ICC)", "", 3),
    ("ica", "Índice cintura-estatura (ICA)", "", 3),
)
_VITALES = (
    ("pas_mmhg", "Presión sistólica (PAS)", "mmHg", 0),
    ("pad_mmhg", "Presión diastólica (PAD)", "mmHg", 0),
    ("pam_mmhg", "Presión arterial media (PAM)", "mmHg", 1),
    ("fc_reposo", "FC en reposo", "lpm", 0),
)


def _numero(valor: Any) -> Optional[float]:
    """Las bases antiguas guardan 0 cuando el indicador aún no existía."""
    return float(valor) if valor else None


def _metrica(clave: str, nombre: str, unidad: str, decimales: int, valores: list, **extra: Any) -> dict:
    return {
        "clave": clave,
        "nombre": nombre,
        "unidad": unidad,
        "decimales": decimales,
        "valores": valores,
        "pareja": None,
        "lado": None,
        **extra,
    }


def _tabaquismo(evaluacion: Evaluacion) -> str:
    estado = evaluacion.tabaquismo or ""
    if not estado:
        return ""
    ipa, _ = calcular_ipa(evaluacion.cigarrillos_dia, evaluacion.anios_fumando)
    return TABAQUISMO.get(estado, estado) + (f" · IPA {ipa:.1f}" if ipa is not None else "")


def _objetivos(evaluacion: Evaluacion) -> str:
    claves = [c for c in (evaluacion.objetivos or "").split(",") if c]
    return ", ".join(OBJETIVOS_ENTRENAMIENTO.get(c, {}).get("nombre", c) for c in claves)


def construir(evaluado_id: int, sesion: Session) -> Optional[dict[str, Any]]:
    """Series por indicador, en orden cronológico. None si hay menos de dos controles."""
    evaluaciones = sesion.exec(
        select(Evaluacion)
        .where(Evaluacion.evaluado_id == evaluado_id)
        .order_by(Evaluacion.fecha_evaluacion, Evaluacion.id)
    ).all()
    if len(evaluaciones) < 2:
        return None

    ids = [e.id for e in evaluaciones]
    resultados = {
        r.evaluacion_id: r
        for r in sesion.exec(select(Resultado).where(Resultado.evaluacion_id.in_(ids))).all()
    }
    pliegues: dict[int, dict[str, float]] = {}
    for p in sesion.exec(select(Pliegue).where(Pliegue.evaluacion_id.in_(ids))).all():
        pliegues.setdefault(p.evaluacion_id, {})[p.sitio] = p.valor_mm

    def leer(clave: str) -> list[Optional[float]]:
        return [
            _numero(getattr(e, clave, None) or getattr(resultados.get(e.id), clave, None))
            for e in evaluaciones
        ]

    def grupo(nombre: str, definiciones: tuple) -> dict[str, Any]:
        return {"nombre": nombre, "metricas": [_metrica(*d, leer(d[0])) for d in definiciones]}

    contornos: list[dict[str, Any]] = []
    for c in CONTORNOS_OPCIONALES:
        if c["bilateral"]:
            claves = {lado: campo_lado(c["campo"], lado) for lado, _ in LADOS}
            for lado, nombre_lado in LADOS:
                otra = claves["der" if lado == "izq" else "izq"]
                contornos.append(
                    _metrica(
                        claves[lado], f"{c['nombre']} · {nombre_lado.lower()}", "cm", 1, leer(claves[lado]),
                        pareja=otra, lado=nombre_lado, titulo=c["nombre"],
                    )
                )
        nombre = f"{c['nombre']} (sin lado)" if c["bilateral"] else c["nombre"]
        contornos.append(_metrica(c["campo"], nombre, "cm", 1, leer(c["campo"])))

    sitios = [
        _metrica(
            f"pliegue_{sitio}", meta["nombre"], "mm", 1,
            [_numero(pliegues.get(e.id, {}).get(sitio)) for e in evaluaciones],
        )
        for sitio, meta in SITIOS_PLIEGUE.items()
    ]

    grupos = [
        grupo("Composición corporal", _COMPOSICION),
        grupo("Cintura y cadera", _CINTURA),
        {"nombre": "Contornos", "metricas": contornos},
        {"nombre": "Pliegues cutáneos", "metricas": sitios},
        grupo("Signos vitales", _VITALES),
    ]
    for g in grupos:
        g["metricas"] = [m for m in g["metricas"] if any(v is not None for v in m["valores"])]

    lectores: list[tuple[str, Callable[[Evaluacion], str]]] = [
        (c["nombre"], lambda e, campo=c["campo"]: (getattr(e, campo, None) or "").strip())
        for c in ANAMNESIS_CAMPOS
    ]
    lectores += [
        ("Tabaquismo", _tabaquismo),
        ("Nivel de actividad", lambda e: NIVELES_ACTIVIDAD.get(e.nivel_actividad, {}).get("nombre", "")),
        ("Objetivos", _objetivos),
        ("Observaciones", lambda e: (e.observaciones or "").strip()),
    ]

    def ecuacion(evaluacion: Evaluacion) -> str:
        clave = getattr(resultados.get(evaluacion.id), "formula_utilizada", "") or ""
        return ECUACIONES.get(clave, {}).get("nombre", "").split(" (")[0]

    return {
        "controles": [
            {
                "id": e.id,
                "fecha": e.fecha_evaluacion.isoformat(),
                "etiqueta": e.fecha_evaluacion.strftime("%d-%m-%Y"),
                "ecuacion": ecuacion(e),
            }
            for e in evaluaciones
        ],
        "grupos": [g for g in grupos if g["metricas"]],
        "textos": [{"nombre": n, "valores": [leer_texto(e) for e in evaluaciones]} for n, leer_texto in lectores],
    }
