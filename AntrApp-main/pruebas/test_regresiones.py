"""Errores corregidos y funciones agregadas en la versión 1.1.0."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest

from pypdf import PdfReader

from aplicacion.bd import iniciar_bd
from aplicacion.configuracion import AUTOR_CORREO, AUTOR_NOMBRE, directorio_respaldos, ruta_bd
from aplicacion.dominio.ecuaciones import calcular_ipa, calcular_presion, clasificar_pam
from aplicacion.servicios import reportes

BASE = {
    "rut_id": "REG-1",
    "nombre_completo": "Persona Regresión",
    "fecha_nacimiento": "1990-01-01",
    "sexo": "M",
    "peso_kg": 80,
    "estatura_cm": 178,
    "perimetro_cintura_cm": 85,
    "perimetro_cadera_cm": 100,
    "pliegues": [
        {"sitio": s, "valor_mm": 10} for s in ("tricipital", "subescapular", "suprailiaco", "abdominal")
    ],
    "ecuacion": "faulkner",
}


def sql(consulta, *parametros):
    conexion = sqlite3.connect(ruta_bd())
    try:
        filas = conexion.execute(consulta, parametros).fetchall()
        conexion.commit()
        return filas
    finally:
        conexion.close()


def guardar(cliente, **cambios):
    respuesta = cliente.post("/api/evaluaciones", json={"confirmar_duplicado": True, **BASE, **cambios})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


@pytest.fixture
def carpeta_pdf(cliente):
    def fijar(ruta):
        return cliente.post("/api/config", json={"directorio_pdf": str(ruta)}).json()

    yield fijar
    fijar("")


def test_guardar_despues_de_eliminar_el_ultimo_control(cliente):
    primero = guardar(cliente)
    assert cliente.delete(f"/api/evaluaciones/{primero['evaluacion_id']}").status_code == 200
    segundo = guardar(cliente)
    assert segundo["valido"] and Path(segundo["ruta_pdf"]).exists()


def test_eliminar_ficha_no_traspasa_pliegues(cliente):
    ajeno = guardar(cliente, rut_id="REG-AJENO")
    assert cliente.delete(f"/api/evaluados/{ajeno['evaluado_id']}").status_code == 200
    nuevo = guardar(cliente, rut_id="REG-NUEVO", pliegues=[])
    assert nuevo["evaluacion_id"] == ajeno["evaluacion_id"]  # SQLite reutiliza el id
    assert sql("SELECT COUNT(*) FROM pliegue WHERE evaluacion_id = ?", nuevo["evaluacion_id"]) == [(0,)]


def test_restos_antiguos_se_limpian_con_respaldo(cliente):
    sql("INSERT INTO pliegue (evaluacion_id, sitio, valor_mm) VALUES (99999, 'abdominal', 10)")
    antes = set(directorio_respaldos().glob("pre_limpieza_*.db"))
    iniciar_bd()
    assert sql("SELECT COUNT(*) FROM pliegue WHERE evaluacion_id = 99999") == [(0,)]
    assert len(set(directorio_respaldos().glob("pre_limpieza_*.db")) - antes) == 1


@pytest.mark.parametrize("rut", ["12:3", "a\\b", "a?b", "../../x", "***", "ñandú 1/2"])
def test_identificadores_con_simbolos_generan_pdf(cliente, rut):
    ruta = Path(guardar(cliente, rut_id=rut)["ruta_pdf"])
    assert ruta.is_file() and ruta.read_bytes()[:4] == b"%PDF"
    assert not set(ruta.name) & set('\\/:*?"<>|')


def test_carpeta_inaccesible_no_bota_la_app(cliente, carpeta_pdf, tmp_path):
    archivo = tmp_path / "no_es_carpeta"
    archivo.write_text("x")
    assert carpeta_pdf(archivo / "pdf")["aviso"]
    for pantalla in ("/", "/nuevo", "/historial", "/config"):
        assert cliente.get(pantalla).status_code == 200
    datos = guardar(cliente, rut_id="REG-CARPETA")
    assert Path(datos["ruta_pdf"]).exists() and datos["aviso_pdf"]


def test_pdf_en_uso_se_guarda_con_otro_nombre(cliente):
    datos = guardar(cliente, rut_id="REG-USO")
    original = Path(datos["ruta_pdf"])
    original.chmod(0o444)
    try:
        respuesta = cliente.post(f"/api/evaluaciones/{datos['evaluacion_id']}/pdf/abrir")
        assert respuesta.status_code == 200
        otra = Path(respuesta.json()["ruta_pdf"])
        assert otra != original and otra.exists()
    finally:
        original.chmod(0o666)


def test_falla_del_pdf_no_pierde_ni_oculta(cliente, monkeypatch):
    def romper(_ficha):
        raise ValueError("falla simulada")

    monkeypatch.setattr(reportes, "generar_pdf", romper)
    datos = guardar(cliente, rut_id="REG-FALLA")
    assert datos["evaluacion_id"] and datos["error_pdf"] and not datos["pdf_abierto"]


def test_cambiar_rut_en_pantalla_no_guarda_en_otra_ficha(cliente):
    uno = guardar(cliente, rut_id="REG-UNO")
    dos = guardar(cliente, rut_id="REG-DOS", evaluado_id=uno["evaluado_id"])
    assert dos["evaluado_id"] != uno["evaluado_id"]


@pytest.mark.parametrize(
    "cambio, campo",
    [
        ({"perimetro_cuello_cm": 999}, "perimetro_cuello_cm"),
        ({"perimetro_brazo_izq_cm": 999}, "perimetro_brazo_izq_cm"),
        ({"fecha_evaluacion": str(date.today() + timedelta(days=2))}, "fecha_evaluacion"),
        ({"fecha_nacimiento": str(date.today() + timedelta(days=2))}, "fecha_nacimiento"),
        ({"pliegues": [{"sitio": "inventado", "valor_mm": 10}]}, "pliegue.inventado"),
        ({"tabaquismo": "fumador", "cigarrillos_dia": 10, "anios_fumando": 80}, "anios_fumando"),
    ],
)
def test_valores_imposibles_se_bloquean(cliente, cambio, campo):
    datos = cliente.post("/api/evaluaciones", json={**BASE, **cambio}).json()
    assert datos["valido"] is False
    assert campo in [a["campo"] for a in datos["alertas"]]


def test_anamnesis_contornos_y_creditos_llegan_al_informe(cliente, monkeypatch):
    html = {}
    original = reportes.pisa.CreatePDF
    monkeypatch.setattr(
        reportes.pisa, "CreatePDF", lambda src, **k: html.update(t=src) or original(src=src, **k)
    )
    datos = guardar(
        cliente,
        rut_id="REG-KINE",
        motivo_consulta="Dolor lumbar <crónico>",
        tabaquismo="fumador",
        cigarrillos_dia=10,
        anios_fumando=15,
        pas_mmhg=120,
        pad_mmhg=80,
        perimetro_brazo_izq_cm=33.5,
        perimetro_brazo_der_cm=35,
        perimetro_cuello_cm=38,
    )
    assert datos["resultado"]["ipa"] == 7.5
    for texto in ("Dolor lumbar &lt;crónico&gt;", "IPA 7.5", "+1.5", "93.3", "Cuello", AUTOR_NOMBRE, AUTOR_CORREO):
        assert texto in html["t"], texto
    ficha = cliente.get(f"/historial/{datos['evaluado_id']}").text
    assert "IPA 7.5" in ficha and "+1.5" in ficha and "93.3" in ficha
    control = cliente.get("/nuevo", params={"evaluado_id": datos["evaluado_id"]}).text
    assert 'value="fumador" selected' in control and "Dolor lumbar" not in control
    configuracion = cliente.get("/config").text
    assert AUTOR_NOMBRE in configuracion and AUTOR_CORREO in configuracion


def test_anamnesis_es_opcional_y_no_fumador_descarta_cigarrillos(cliente):
    assert guardar(cliente, rut_id="REG-SIN")["resultado"]["ipa"] is None
    datos = guardar(cliente, rut_id="REG-NF", tabaquismo="nunca", cigarrillos_dia=10, anios_fumando=5)
    assert datos["resultado"]["ipa"] is None


def test_formulas_ipa_y_pam():
    assert calcular_ipa(20, 10)[0] == 10.0
    assert calcular_ipa(None, 10) == (None, None)
    assert calcular_presion(120, 80)[0] == 93.3
    assert clasificar_pam(93.3).startswith("Rango habitual")
    assert clasificar_pam(106.7).startswith("Elevada")
    assert clasificar_pam(65).startswith("Baja")


def test_restaurar_respaldo_antiguo_actualiza_el_esquema(cliente, tmp_path):
    guardar(cliente, rut_id="REG-RESP", perimetro_brazo_cm=33)
    antiguo = tmp_path / "antiguo.db"
    antiguo.write_bytes(cliente.get("/api/respaldo").content)
    conexion = sqlite3.connect(antiguo)
    for columna in ("perimetro_brazo_izq_cm", "motivo_consulta", "tabaquismo"):
        conexion.execute(f"ALTER TABLE evaluacion DROP COLUMN {columna}")
    conexion.commit()
    conexion.close()

    respuesta = cliente.post(
        "/api/respaldo/restaurar", files={"archivo": ("antiguo.db", antiguo.read_bytes())}
    )
    assert respuesta.status_code == 200
    evaluado_id = sql("SELECT id FROM evaluado WHERE rut_id = 'REG-RESP'")[0][0]
    assert "Brazo relajado (sin lado)" in cliente.get(f"/historial/{evaluado_id}").text
    assert guardar(cliente, rut_id="REG-RESP")["valido"]


def test_respaldo_invalido_conserva_los_datos(cliente):
    total = sql("SELECT COUNT(*) FROM evaluacion")
    basura = b"SQLite format 3\x00" + b"x" * 500
    respuesta = cliente.post("/api/respaldo/restaurar", files={"archivo": ("a.db", basura)})
    assert respuesta.status_code == 400
    assert sql("SELECT COUNT(*) FROM evaluacion") == total


def test_logo_corrupto_se_rechaza(cliente):
    respuesta = cliente.post("/api/config/logo", files={"archivo": ("logo.png", b"no soy imagen")})
    assert respuesta.status_code == 400


@pytest.mark.parametrize("parrafos", range(0, 60, 6))
def test_creditos_en_cada_hoja_y_ninguna_vacia(cliente, parrafos):
    datos = guardar(cliente, rut_id="REG-HOJAS", observaciones="Línea de observación\n" * parrafos)
    for hoja in PdfReader(datos["ruta_pdf"]).pages:
        texto = hoja.extract_text()
        assert AUTOR_NOMBRE in texto and AUTOR_CORREO in texto
        cuerpo = texto.split("19.628.")[-1].replace(AUTOR_NOMBRE, "").replace(AUTOR_CORREO, "")
        assert len(cuerpo.strip()) > 100, "hoja sin contenido propio"


def test_ficha_y_control_repetidos_piden_confirmacion(cliente):
    def intentar(**cambios):
        return cliente.post("/api/evaluaciones", json={**BASE, **cambios})

    uno = guardar(cliente, rut_id="11.222.333-4", nombre_completo="Ana Pérez")
    total = sql("SELECT COUNT(*) FROM evaluacion")

    mismo_dia = intentar(rut_id="112223334", nombre_completo="ana perez")
    assert mismo_dia.status_code == 409 and "ya tiene un control" in mismo_dia.json()["detail"]
    otro_nombre = intentar(rut_id="11222333-4", nombre_completo="Luis Soto", fecha_evaluacion="2024-01-01")
    assert otro_nombre.status_code == 409 and "ya pertenece a Ana Pérez" in otro_nombre.json()["detail"]
    homonimo = intentar(rut_id="OTRO-RUT", nombre_completo="ANA PEREZ")
    assert homonimo.status_code == 409 and "Ya existe una ficha" in homonimo.json()["detail"]
    assert sql("SELECT COUNT(*) FROM evaluacion") == total

    otra_fecha = intentar(rut_id="112223334", nombre_completo="Ana Perez", fecha_evaluacion="2024-01-01")
    assert otra_fecha.status_code == 200 and otra_fecha.json()["evaluado_id"] == uno["evaluado_id"]


def test_codigos_que_no_son_rut_no_se_mezclan():
    from aplicacion.servicios.evaluaciones import normalizar_rut

    assert normalizar_rut("12.345.678-k") == normalizar_rut("12345678K")
    assert normalizar_rut("P-001") != normalizar_rut("P001")
    assert normalizar_rut("1-11") != normalizar_rut("11-1")


@pytest.mark.parametrize("termino", ["nunez jose", "José Núñez", "15.666", "15666777", "15.666.777-8"])
def test_busqueda_tolera_acentos_orden_y_puntos(cliente, termino):
    guardar(cliente, rut_id="15.666.777-8", nombre_completo="José Núñez Vera")
    encontrados = cliente.get("/api/buscar", params={"busqueda": termino}).json()
    assert [e["rut_id"] for e in encontrados] == ["15.666.777-8"]
    assert encontrados[0]["controles"] >= 1


def test_datos_previos_para_autocompletar(cliente):
    datos = guardar(cliente, rut_id="REG-PREVIA", motivo_consulta="Control", alergias="Látex", tabaquismo="nunca")
    previa = cliente.get(f"/api/evaluados/{datos['evaluado_id']}/previa").json()
    assert previa["fecha_nacimiento"] == "1990-01-01" and previa["controles"] == 1
    assert previa["anamnesis"]["alergias"] == "Látex" and "motivo_consulta" not in previa["anamnesis"]


def test_seguimiento_entre_controles(cliente):
    from aplicacion.bd import ambito_sesion
    from aplicacion.servicios import seguimiento

    uno = guardar(cliente, rut_id="REG-SEG", fecha_evaluacion="2025-03-01", peso_kg=80, alergias="Látex")
    with ambito_sesion() as sesion:
        assert seguimiento.construir(uno["evaluado_id"], sesion) is None
    # Se registra antes un control más nuevo: el orden lo da la fecha, no el ingreso.
    guardar(cliente, rut_id="REG-SEG", peso_kg=76, perimetro_brazo_izq_cm=33)
    guardar(cliente, rut_id="REG-SEG", fecha_evaluacion="2025-06-01", peso_kg=78, pliegues=[])
    with ambito_sesion() as sesion:
        datos = seguimiento.construir(uno["evaluado_id"], sesion)
    metricas = {m["clave"]: m["valores"] for g in datos["grupos"] for m in g["metricas"]}
    assert metricas["peso_kg"] == [80, 78, 76]
    assert metricas["perimetro_brazo_izq_cm"] == [None, None, 33]
    assert metricas["pliegue_tricipital"] == [10, None, 10]
    assert metricas["pct_masa_grasa"][1] is None
    assert "perimetro_cuello_cm" not in metricas
    assert {t["nombre"]: t["valores"] for t in datos["textos"]}["Alergias"] == ["Látex", "", ""]
    assert 'id="datos-seguimiento"' in cliente.get(f"/historial/{uno['evaluado_id']}").text


def test_logo_se_recorta_y_conserva_proporcion():
    import io

    from PIL import Image

    lienzo = Image.new("RGB", (400, 400), "white")
    lienzo.paste((200, 20, 20), (100, 150, 300, 250))
    bufer = io.BytesIO()
    lienzo.save(bufer, "PNG")
    logo = reportes._logo_ajustado(bufer.getvalue())
    assert logo["ancho"] / logo["alto"] == pytest.approx(2, abs=0.05)
    assert logo["alto"] <= reportes.LOGO_ALTO_PT and logo["ancho"] <= reportes.LOGO_ANCHO_PT


@pytest.mark.parametrize("lineas", range(1, 26, 3))
def test_titulos_del_pdf_no_quedan_separados_de_su_tabla(cliente, lineas):
    datos = guardar(
        cliente, rut_id="REG-TITULOS", antecedentes_morbidos="\n".join(["Antecedente"] * lineas),
        perimetro_brazo_izq_cm=33, perimetro_brazo_der_cm=34, perimetro_cuello_cm=38,
        pas_mmhg=120, pad_mmhg=80, fc_reposo=60,
    )
    for hoja in PdfReader(datos["ruta_pdf"]).pages:
        ultima = hoja.extract_text().strip().splitlines()[-1]
        # La sección de IMC termina en una imagen, así que su título es el último texto.
        assert not (ultima.isupper() and len(ultima) > 8) or "(IMC)" in ultima, ultima
