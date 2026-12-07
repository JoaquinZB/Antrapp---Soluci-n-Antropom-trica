PAYLOAD = {
    "rut_id": "12.345.678-9",
    "nombre_completo": "Paciente de Prueba",
    "fecha_nacimiento": "1995-04-12",
    "sexo": "M",
    "peso_kg": 72.5,
    "talla_m": 1.76,
    "perimetro_cintura_cm": 82.0,
    "perimetro_cadera_cm": 98.0,
    "perimetro_brazo_cm": 31.0,
    "pliegues": [
        {"sitio": "tricipital", "valor_mm": 10.0},
        {"sitio": "subescapular", "valor_mm": 12.0},
        {"sitio": "suprailiaco", "valor_mm": 13.0},
        {"sitio": "abdominal", "valor_mm": 15.0},
    ],
    "ecuacion": "auto",
    "observaciones": "Primera medición de control",
}


def test_panel_inicial_responde(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "AntrApp" in respuesta.text


def test_pantallas_principales(cliente):
    for ruta in ("/nuevo", "/historial", "/guia", "/config"):
        assert cliente.get(ruta).status_code == 200, ruta


def test_estaticos_disponibles(cliente):
    for ruta in ("/estaticos/css/estilos.css", "/estaticos/js/comun.js"):
        assert cliente.get(ruta).status_code == 200, ruta


def test_calculo_valido(cliente):
    respuesta = cliente.post("/api/calcular", json=PAYLOAD)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["valido"] is True
    assert datos["resultado"]["formula_utilizada"] == "faulkner"
    assert datos["resultado"]["imc"] > 0
    assert datos["recomendaciones"]


def test_calculo_bloquea_valores_fuera_de_rango(cliente):
    invalido = {**PAYLOAD, "peso_kg": 900.0}
    respuesta = cliente.post("/api/calcular", json=invalido)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["valido"] is False
    assert datos["resultado"] is None
    assert any(a["campo"] == "peso_kg" for a in datos["alertas"])


def test_calculo_bloquea_pliegue_negativo(cliente):
    invalido = {**PAYLOAD, "pliegues": [{"sitio": "tricipital", "valor_mm": -3.0}]}
    respuesta = cliente.post("/api/calcular", json=invalido)
    datos = respuesta.json()
    assert datos["valido"] is False


def test_guardar_evaluacion_y_generar_pdf(cliente):
    guardado = cliente.post("/api/evaluaciones", json=PAYLOAD)
    assert guardado.status_code == 200
    datos = guardado.json()
    assert datos["valido"] is True
    evaluacion_id = datos["evaluacion_id"]
    assert evaluacion_id

    pdf = cliente.get(f"/api/evaluaciones/{evaluacion_id}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"
    assert len(pdf.content) > 4000


def test_historial_muestra_al_evaluado(cliente):
    cliente.post("/api/evaluaciones", json=PAYLOAD)
    respuesta = cliente.get("/historial", params={"busqueda": "Prueba"})
    assert respuesta.status_code == 200
    assert "Paciente de Prueba" in respuesta.text


def test_configuracion_se_guarda(cliente):
    respuesta = cliente.post(
        "/api/config",
        json={
            "nombre_profesional": "Kin. Prueba",
            "titulo_rol": "Kinesiólogo",
            "ecuacion_defecto": "faulkner",
        },
    )
    assert respuesta.status_code == 200
    assert cliente.get("/api/config").json()["nombre_profesional"] == "Kin. Prueba"


def test_respaldo_descarga_la_base(cliente):
    respuesta = cliente.get("/api/respaldo")
    assert respuesta.status_code == 200
    assert respuesta.content[:15] == b"SQLite format 3"
