from datetime import date

import pytest

from aplicacion.dominio.catalogos import FAULKNER_SITIOS
from aplicacion.dominio.ecuaciones import (
    calcular,
    calcular_icc,
    calcular_imc,
    clasificar_grasa,
    clasificar_icc,
    clasificar_imc,
    durnin_womersley,
    edad_en_anios,
    elegir_ecuacion,
    faulkner,
    siri,
)

PLIEGUES_FAULKNER = {
    "tricipital": 10.0,
    "subescapular": 12.0,
    "suprailiaco": 14.0,
    "abdominal": 16.0,
}


def test_imc():
    assert calcular_imc(70.0, 1.75) == pytest.approx(22.857, abs=1e-3)


def test_icc():
    assert calcular_icc(80.0, 100.0) == pytest.approx(0.8)


def test_faulkner_suma_cuatro_pliegues():
    assert faulkner(PLIEGUES_FAULKNER) == pytest.approx(13.739, abs=1e-3)


def test_faulkner_requiere_los_cuatro_sitios():
    incompleto = {sitio: 10.0 for sitio in FAULKNER_SITIOS[:-1]}
    with pytest.raises(KeyError):
        faulkner(incompleto)


def test_siri():
    assert siri(1.06) == pytest.approx(16.981, abs=1e-3)


def test_durnin_womersley_hombre_25():
    pliegues = {"biceps": 8.0, "tricipital": 10.0, "subescapular": 12.0, "suprailiaco": 14.0}
    assert durnin_womersley(pliegues, 25, "M") == pytest.approx(17.32, abs=0.15)


def test_durnin_womersley_usa_coeficientes_por_sexo():
    pliegues = {"biceps": 12.0, "tricipital": 18.0, "subescapular": 14.0, "suprailiaco": 16.0}
    hombre = durnin_womersley(pliegues, 35, "M")
    mujer = durnin_womersley(pliegues, 35, "F")
    assert hombre != pytest.approx(mujer, abs=0.1)


def test_ecuacion_automatica_prefiere_durnin_cuando_hay_biceps():
    pliegues = {"biceps": 8.0, "tricipital": 10.0, "subescapular": 12.0, "suprailiaco": 14.0}
    efectiva, avisos = elegir_ecuacion("auto", pliegues, 30)
    assert efectiva == "durnin_womersley"
    assert avisos == []


def test_ecuacion_automatica_cae_en_faulkner_sin_biceps():
    efectiva, avisos = elegir_ecuacion("auto", PLIEGUES_FAULKNER, 30)
    assert efectiva == "faulkner"
    assert avisos == []


def test_ecuacion_incompleta_no_calcula():
    efectiva, avisos = elegir_ecuacion("faulkner", {"tricipital": 10.0}, 30)
    assert efectiva == "ninguna"
    assert avisos


def test_clasificaciones():
    assert clasificar_imc(17.0) == "Bajo peso"
    assert clasificar_imc(22.0) == "Rango normal"
    assert clasificar_imc(27.0) == "Sobrepeso"
    assert clasificar_imc(33.0) == "Obesidad"
    assert clasificar_icc(0.95, "M") == "Riesgo elevado"
    assert clasificar_icc(0.80, "M") == "Rango esperado"
    assert clasificar_grasa(12.0, "M") == "Atlético"


def test_edad_en_anios():
    assert edad_en_anios(date(2000, 6, 15), date(2026, 12, 1)) == 26
    assert edad_en_anios(date(2000, 12, 15), date(2026, 12, 1)) == 25


def test_calculo_completo_coherente():
    resultado = calcular(
        peso_kg=70.0,
        talla_m=1.75,
        cintura_cm=80.0,
        cadera_cm=100.0,
        pliegues=PLIEGUES_FAULKNER,
        edad=30,
        sexo="M",
        ecuacion="faulkner",
    )
    assert resultado.formula_utilizada == "faulkner"
    assert resultado.imc == pytest.approx(22.86, abs=0.01)
    assert resultado.pct_masa_grasa == pytest.approx(13.74, abs=0.01)
    assert resultado.kg_masa_grasa + resultado.kg_masa_libre_grasa == pytest.approx(70.0, abs=0.02)
