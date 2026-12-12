import re
import unicodedata
from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy import func
from sqlmodel import Session, select

from ..dominio import recomendaciones
from ..dominio.catalogos import ANAMNESIS_CAMPOS, CONTORNOS_OPCIONALES, TABAQUISMO, campo_lado
from ..dominio.ecuaciones import (
    ResultadoCalculo,
    calcular,
    calcular_ipa,
    clasificar_pam,
    edad_en_anios,
)
from ..dominio.validacion import CAMPOS_CONTORNOS, validar
from ..esquemas import EvaluacionEntrada
from ..modelos import ConfiguracionEvaluador, Evaluacion, Evaluado, Pliegue, Resultado


def _resolver_talla_m(payload: EvaluacionEntrada) -> Optional[float]:
    if payload.estatura_cm is not None:
        return round(float(payload.estatura_cm) / 100.0, 4)
    if payload.talla_m is not None:
        return float(payload.talla_m)
    return None


def _datos_tabaquismo(payload: EvaluacionEntrada) -> dict[str, Optional[float]]:
    """Cigarrillos y años solo aplican a quien fuma o fumó."""
    aplica = payload.tabaquismo in ("fumador", "exfumador")
    return {
        "cigarrillos_dia": payload.cigarrillos_dia if aplica else None,
        "anios_fumando": payload.anios_fumando if aplica else None,
    }


def _datos_base(payload: EvaluacionEntrada) -> dict[str, Any]:
    return {
        "peso_kg": payload.peso_kg,
        "estatura_cm": payload.estatura_cm,
        "talla_m": _resolver_talla_m(payload),
        "perimetro_cintura_cm": payload.perimetro_cintura_cm,
        "perimetro_cadera_cm": payload.perimetro_cadera_cm,
        **{campo: getattr(payload, campo) for campo in CAMPOS_CONTORNOS},
        "fecha_nacimiento": payload.fecha_nacimiento,
        "fecha_evaluacion": payload.fecha_evaluacion,
        **_datos_tabaquismo(payload),
        "fc_reposo": payload.fc_reposo,
        "pas_mmhg": payload.pas_mmhg,
        "pad_mmhg": payload.pad_mmhg,
    }


def _pliegues_dict(payload: EvaluacionEntrada) -> dict[str, float]:
    return {p.sitio: float(p.valor_mm) for p in payload.pliegues if p.sitio}


def _edad(payload: EvaluacionEntrada) -> Optional[int]:
    if payload.edad is not None:
        return int(payload.edad)
    if payload.fecha_nacimiento is None:
        return None
    if payload.fecha_evaluacion is not None:
        try:
            return edad_en_anios(payload.fecha_nacimiento, payload.fecha_evaluacion)
        except TypeError:
            ref = payload.fecha_evaluacion
            nac = payload.fecha_nacimiento
            anios = ref.year - nac.year - ((ref.month, ref.day) < (nac.month, nac.day))
            return max(anios, 0)
    return edad_en_anios(payload.fecha_nacimiento)


def serializar(resultado: ResultadoCalculo) -> dict[str, Any]:
    return {
        "formula_utilizada": resultado.formula_utilizada,
        "imc": resultado.imc,
        "icc": resultado.icc,
        "ica": resultado.ica,
        "pct_masa_grasa": resultado.pct_masa_grasa,
        "kg_masa_grasa": resultado.kg_masa_grasa,
        "kg_masa_libre_grasa": resultado.kg_masa_libre_grasa,
        "exceso_grasa_kg": resultado.exceso_grasa_kg,
        "tmb_kcal": resultado.tmb_kcal,
        "get_kcal": resultado.get_kcal,
        "nivel_actividad": resultado.nivel_actividad,
        "gasto_por_nivel": resultado.gasto_por_nivel,
        "clasificacion_imc": resultado.clasificacion_imc,
        "clasificacion_icc": resultado.clasificacion_icc,
        "clasificacion_ica": resultado.clasificacion_ica,
        "clasificacion_grasa": resultado.clasificacion_grasa,
        "pam_mmhg": resultado.pam_mmhg,
        "clasificacion_pam": clasificar_pam(resultado.pam_mmhg),
        "clasificacion_pa": resultado.clasificacion_pa,
        "fc_max": resultado.fc_max,
        "fc_reserva": resultado.fc_reserva,
        "zonas_karvonen": resultado.zonas_karvonen,
        "objetivos": resultado.objetivos,
        "advertencias": resultado.advertencias,
    }


def preparar(payload: EvaluacionEntrada) -> dict[str, Any]:
    datos = _datos_base(payload)
    pliegues = _pliegues_dict(payload)
    edad = _edad(payload)
    datos["edad"] = edad

    alertas = validar(datos, pliegues)
    if alertas:
        return {"valido": False, "alertas": alertas, "resultado": None, "recomendaciones": []}

    talla_m = float(datos["talla_m"] or 0)
    resultado = calcular(
        peso_kg=float(payload.peso_kg or 0),
        talla_m=talla_m,
        cintura_cm=float(payload.perimetro_cintura_cm or 0),
        cadera_cm=float(payload.perimetro_cadera_cm or 0),
        pliegues=pliegues,
        edad=edad,
        sexo=payload.sexo,
        ecuacion=payload.ecuacion,
        nivel_actividad=payload.nivel_actividad,
        fc_reposo=payload.fc_reposo,
        pas_mmhg=payload.pas_mmhg,
        pad_mmhg=payload.pad_mmhg,
        objetivos=payload.objetivos,
    )

    bloques = recomendaciones.generar(resultado)
    ipa, clasificacion_ipa = calcular_ipa(datos["cigarrillos_dia"], datos["anios_fumando"])
    return {
        "valido": True,
        "alertas": [],
        "resultado": {**serializar(resultado), "ipa": ipa, "clasificacion_ipa": clasificacion_ipa},
        "recomendaciones": bloques,
        "edad": edad,
    }


class EvaluacionDuplicada(Exception):
    """La evaluación parece repetida y falta que el usuario lo confirme."""


def normalizar_texto(texto: str) -> str:
    """Sin acentos, mayúsculas ni espacios repetidos."""
    plano = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(plano.casefold().split())


def normalizar_rut(identificador: str) -> str:
    """12.345.678-9, 12345678-9 y 123456789 son la misma persona; otros códigos se respetan."""
    compacto = "".join((identificador or "").split())
    if re.fullmatch(r"\d{1,2}\.?\d{3}\.?\d{3}-?[\dkK]", compacto):
        return compacto.replace(".", "").replace("-", "").upper()
    return normalizar_texto(identificador) or compacto


def evaluado_por_rut(rut: str, sesion: Session) -> Optional[Evaluado]:
    exacto = sesion.exec(select(Evaluado).where(Evaluado.rut_id == rut.strip())).first()
    if exacto is not None:
        return exacto
    buscado = normalizar_rut(rut)
    return next((e for e in sesion.exec(select(Evaluado)).all() if normalizar_rut(e.rut_id) == buscado), None)


def posibles_duplicados(payload: EvaluacionEntrada, sesion: Session) -> list[str]:
    """Motivos para creer que la ficha o el control ya existen."""
    rut, nombre = payload.rut_id.strip(), payload.nombre_completo.strip()
    if not rut or not nombre:
        return []
    avisos = []
    evaluado = evaluado_por_rut(rut, sesion)
    if evaluado is None:
        for otro in sesion.exec(select(Evaluado)).all():
            if normalizar_texto(otro.nombre_completo) == normalizar_texto(nombre):
                avisos.append(
                    f"Ya existe una ficha de {otro.nombre_completo} con RUT/ID {otro.rut_id}. "
                    f"Si continúas, se creará otra ficha con RUT/ID {rut}."
                )
        return avisos

    renombra = normalizar_texto(evaluado.nombre_completo) != normalizar_texto(nombre)
    if renombra and payload.evaluado_id != evaluado.id:
        avisos.append(
            f"El RUT/ID {evaluado.rut_id} ya pertenece a {evaluado.nombre_completo}. "
            f"Si continúas, el control quedará en esa ficha y su nombre cambiará a {nombre}."
        )
    fecha = payload.fecha_evaluacion or date.today()
    for control in sesion.exec(select(Evaluacion).where(Evaluacion.evaluado_id == evaluado.id)).all():
        if control.fecha_evaluacion.date() == fecha:
            avisos.append(
                f"{evaluado.nombre_completo} ya tiene un control del {fecha:%d-%m-%Y} "
                f"(informe N° {control.id:04d}). Si continúas, se guardará otro con la misma fecha."
            )
            break
    return avisos


def _resolver_evaluado(payload: EvaluacionEntrada, sesion: Session) -> Evaluado:
    rut = (payload.rut_id or "").strip()
    nombre = (payload.nombre_completo or "").strip()
    if not rut:
        raise ValueError("El RUT o identificador del evaluado es obligatorio.")
    if not nombre:
        raise ValueError("El nombre del evaluado es obligatorio.")

    # El RUT manda: si se cambió en pantalla, el control no puede quedar en otra ficha.
    encontrado = evaluado_por_rut(rut, sesion)
    if encontrado is not None:
        encontrado.nombre_completo = nombre
        if payload.fecha_nacimiento is not None:
            encontrado.fecha_nacimiento = payload.fecha_nacimiento
        encontrado.sexo = payload.sexo
        sesion.add(encontrado)
        return encontrado

    nuevo = Evaluado(
        rut_id=rut,
        nombre_completo=nombre,
        fecha_nacimiento=payload.fecha_nacimiento,
        sexo=payload.sexo,
    )
    sesion.add(nuevo)
    sesion.flush()
    return nuevo


def guardar(payload: EvaluacionEntrada, sesion: Session) -> dict[str, Any]:
    preparado = preparar(payload)
    if not preparado["valido"]:
        return preparado

    if not payload.confirmar_duplicado:
        avisos = posibles_duplicados(payload, sesion)
        if avisos:
            raise EvaluacionDuplicada("\n\n".join(avisos))

    evaluado = _resolver_evaluado(payload, sesion)
    talla_m = float(_resolver_talla_m(payload) or 0)

    ahora = datetime.now()
    if payload.fecha_evaluacion and payload.fecha_evaluacion != ahora.date():
        fecha_ev = datetime.combine(payload.fecha_evaluacion, datetime.min.time().replace(hour=12))
    else:
        fecha_ev = ahora

    evaluacion = Evaluacion(
        evaluado_id=evaluado.id,
        fecha_evaluacion=fecha_ev,
        peso_kg=float(payload.peso_kg or 0),
        talla_m=talla_m,
        perimetro_cintura_cm=float(payload.perimetro_cintura_cm or 0),
        perimetro_cadera_cm=float(payload.perimetro_cadera_cm or 0),
        **{campo: getattr(payload, campo) for campo in CAMPOS_CONTORNOS},
        **{c["campo"]: getattr(payload, c["campo"]).strip() for c in ANAMNESIS_CAMPOS},
        tabaquismo=payload.tabaquismo,
        **_datos_tabaquismo(payload),
        nivel_actividad=payload.nivel_actividad or "moderado",
        fc_reposo=payload.fc_reposo,
        pas_mmhg=payload.pas_mmhg,
        pad_mmhg=payload.pad_mmhg,
        objetivos=",".join(payload.objetivos or []),
        observaciones=payload.observaciones or "",
    )
    sesion.add(evaluacion)
    sesion.flush()

    for sitio, valor in _pliegues_dict(payload).items():
        sesion.add(Pliegue(evaluacion_id=evaluacion.id, sitio=sitio, valor_mm=valor))

    datos = preparado["resultado"]
    resultado = Resultado(
        evaluacion_id=evaluacion.id,
        formula_utilizada=datos["formula_utilizada"],
        imc=datos["imc"],
        icc=datos["icc"],
        ica=datos["ica"],
        pct_masa_grasa=datos["pct_masa_grasa"],
        kg_masa_grasa=datos["kg_masa_grasa"],
        kg_masa_libre_grasa=datos["kg_masa_libre_grasa"],
        exceso_grasa_kg=datos["exceso_grasa_kg"],
        tmb_kcal=datos["tmb_kcal"],
        get_kcal=datos["get_kcal"],
        pam_mmhg=datos["pam_mmhg"],
        fc_max=datos["fc_max"],
        clasificacion_imc=datos["clasificacion_imc"],
        clasificacion_icc=datos["clasificacion_icc"],
        clasificacion_ica=datos["clasificacion_ica"],
        clasificacion_grasa=datos["clasificacion_grasa"],
        recomendaciones=recomendaciones.texto_plano(preparado["recomendaciones"]),
    )
    sesion.add(resultado)
    sesion.commit()

    preparado["evaluado_id"] = evaluado.id
    preparado["evaluacion_id"] = evaluacion.id
    return preparado


def eliminar_evaluacion(evaluacion: Evaluacion, sesion: Session) -> None:
    """Elimina el control con sus pliegues y resultado (sin confirmar la transacción)."""
    for modelo in (Pliegue, Resultado):
        for fila in sesion.exec(select(modelo).where(modelo.evaluacion_id == evaluacion.id)).all():
            sesion.delete(fila)
    sesion.flush()
    sesion.delete(evaluacion)
    sesion.flush()


def resumen_contornos(evaluacion: Evaluacion) -> dict[str, list[dict[str, Any]]]:
    """Contornos registrados: únicos (o antiguos sin lado) y bilaterales con su diferencia."""
    unicos: list[dict[str, Any]] = []
    bilaterales: list[dict[str, Any]] = []
    for contorno in CONTORNOS_OPCIONALES:
        campo, nombre = contorno["campo"], contorno["nombre"]
        valor = getattr(evaluacion, campo, None)
        if valor is not None:
            unicos.append({"nombre": nombre, "valor": valor, "sin_lado": contorno["bilateral"]})
        if not contorno["bilateral"]:
            continue
        izq = getattr(evaluacion, campo_lado(campo, "izq"), None)
        der = getattr(evaluacion, campo_lado(campo, "der"), None)
        if izq is None and der is None:
            continue
        diferencia = round(der - izq, 1) if izq is not None and der is not None else None
        bilaterales.append({"nombre": nombre, "izq": izq, "der": der, "diferencia": diferencia})
    return {"unicos": unicos, "bilaterales": bilaterales}


def resumen_anamnesis(evaluacion: Evaluacion) -> list[dict[str, str]]:
    """Solo los apartados de anamnesis que tienen contenido."""
    filas = []
    for campo in ANAMNESIS_CAMPOS:
        texto = (getattr(evaluacion, campo["campo"], None) or "").strip()
        if texto:
            filas.append({"nombre": campo["nombre"], "texto": texto})
    estado = evaluacion.tabaquismo or ""
    if estado:
        texto = TABAQUISMO.get(estado, estado)
        ipa, clasificacion = calcular_ipa(evaluacion.cigarrillos_dia, evaluacion.anios_fumando)
        if evaluacion.cigarrillos_dia is not None:
            texto += f" · {evaluacion.cigarrillos_dia:g} cigarrillos/día"
        if evaluacion.anios_fumando is not None:
            texto += f" · {evaluacion.anios_fumando:g} años"
        if ipa is not None:
            texto += f" · IPA {ipa:.1f} paquetes/año: {clasificacion}"
        filas.append({"nombre": "Tabaquismo", "texto": texto})
    return filas


def obtener_ficha(evaluacion_id: int, sesion: Session) -> Optional[dict[str, Any]]:
    evaluacion = sesion.get(Evaluacion, evaluacion_id)
    if evaluacion is None:
        return None
    evaluado = sesion.get(Evaluado, evaluacion.evaluado_id)
    resultado = sesion.exec(
        select(Resultado).where(Resultado.evaluacion_id == evaluacion_id)
    ).first()
    pliegues = sesion.exec(select(Pliegue).where(Pliegue.evaluacion_id == evaluacion_id)).all()
    config = sesion.get(ConfiguracionEvaluador, 1)
    return {
        "evaluacion": evaluacion,
        "evaluado": evaluado,
        "resultado": resultado,
        "pliegues": pliegues,
        "config": config,
    }


def historial(evaluado_id: int, sesion: Session) -> list[dict[str, Any]]:
    evaluaciones = sesion.exec(
        select(Evaluacion)
        .where(Evaluacion.evaluado_id == evaluado_id)
        .order_by(Evaluacion.fecha_evaluacion.desc(), Evaluacion.id.desc())
    ).all()
    fichas = []
    for evaluacion in evaluaciones:
        resultado = sesion.exec(
            select(Resultado).where(Resultado.evaluacion_id == evaluacion.id)
        ).first()
        fichas.append({"evaluacion": evaluacion, "resultado": resultado})
    return fichas


def buscar_evaluados(termino: str, sesion: Session, limite: int = 30) -> list[Evaluado]:
    """Busca por nombre (sin importar acentos ni orden) o por RUT con o sin puntos."""
    evaluados = sesion.exec(select(Evaluado).order_by(Evaluado.fecha_registro.desc())).all()
    palabras = normalizar_texto(termino).split()
    if not palabras:
        return evaluados[:limite]

    def compacto(texto: str) -> str:
        return re.sub(r"[.\-\s]", "", texto).casefold()

    codigo = compacto(termino)
    filtrados = [
        e for e in evaluados
        if all(p in normalizar_texto(e.nombre_completo) for p in palabras)
        or (codigo and codigo in compacto(e.rut_id))
    ]
    return filtrados[:limite]


def resumen_controles(evaluados: list[Evaluado], sesion: Session) -> dict[int, dict[str, Any]]:
    """Cantidad de controles y fecha del último, por evaluado."""
    ids = [e.id for e in evaluados]
    filas = sesion.exec(
        select(Evaluacion.evaluado_id, func.count(Evaluacion.id), func.max(Evaluacion.fecha_evaluacion))
        .where(Evaluacion.evaluado_id.in_(ids))
        .group_by(Evaluacion.evaluado_id)
    ).all()
    resumen = {i: {"controles": 0, "ultimo": None} for i in ids}
    for evaluado_id, total, ultimo in filas:
        resumen[evaluado_id] = {"controles": total, "ultimo": ultimo.strftime("%d-%m-%Y")}
    return resumen


def resumen_panel(sesion: Session) -> dict[str, Any]:
    evaluados = sesion.exec(select(Evaluado)).all()
    evaluaciones = sesion.exec(
        select(Evaluacion).order_by(Evaluacion.fecha_evaluacion.desc(), Evaluacion.id.desc()).limit(6)
    ).all()
    recientes = []
    for evaluacion in evaluaciones:
        evaluado = sesion.get(Evaluado, evaluacion.evaluado_id)
        resultado = sesion.exec(
            select(Resultado).where(Resultado.evaluacion_id == evaluacion.id)
        ).first()
        recientes.append({"evaluacion": evaluacion, "evaluado": evaluado, "resultado": resultado})
    return {
        "total_evaluados": len(evaluados),
        "total_evaluaciones": len(sesion.exec(select(Evaluacion)).all()),
        "recientes": recientes,
        "hoy": datetime.now(),
    }
