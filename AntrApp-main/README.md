# AntrApp

Aplicación de escritorio **100% offline** para evaluación antropométrica y
composición corporal. Interfaz web local servida por FastAPI en `127.0.0.1`,
persistencia en SQLite y reportes PDF generados en el propio equipo.

Sin internet, sin CDN, sin servicios externos: todos los datos biométricos se
quedan en el computador donde se ejecuta.

## Qué hace

- Registro de evaluados y sesiones de medición con cálculo en vivo.
- Validación biológica que bloquea valores imposibles antes de calcular.
- IMC, índice cintura-cadera, Faulkner (1986), Durnin-Womersley (1974) y Siri (1961).
- Recomendaciones educativas por indicador.
- Reporte PDF con gráficos de composición corporal e IMC.
- Anamnesis opcional con índice paquetes/año (IPA).
- Contornos por lado (izquierdo/derecho), PAM y zonas de Karvonen.
- Historial, evolución entre controles y re-emisión de informes.
- Configuración del profesional y respaldo manual de la base.

## Stack

pywebview · FastAPI · uvicorn · SQLModel/SQLite · Jinja2 · xhtml2pdf ·
matplotlib · PyInstaller · pytest

## Ejecutar

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

En Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

## Pruebas

```bash
python -m pytest pruebas -q
```

## Generar el ejecutable

```powershell
pyinstaller AntrApp.spec --noconfirm
```

El resultado queda en `dist\AntrApp\AntrApp.exe`.

## Documentación

La estructura completa —árbol de carpetas, modelo de datos, ecuaciones,
endpoints, trazabilidad de requerimientos y resolución de problemas— está en
[`ESTRUCTURA.md`](ESTRUCTURA.md).

## Créditos

Desarrollado por Joaquín Zapata Bustos · Joaquinzabu@gmail.com

## Alcance

Software de apoyo al cálculo y presentación de datos antropométricos. Las
recomendaciones que emite son generales y educativas: no constituye diagnóstico
médico ni prescripción clínica.
