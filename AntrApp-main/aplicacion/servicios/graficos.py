import io
import math
import unicodedata
from typing import Optional

import matplotlib

matplotlib.use("Agg")

from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from PIL import Image, ImageDraw

CIAN = "#0891b2"
CIAN_CLARO = "#a5f3fc"
CIAN_SUAVE = "#cffafe"
AMBAR = "#d97706"
ROJO = "#dc2626"
TINTA = "#0b1f2a"
GRIS = "#4a6572"

FONDO_MARCA = (11, 31, 42, 255)
PISTA_MARCA = (31, 74, 94, 255)
CIAN_MARCA = (34, 211, 238, 255)
BLANCO = (255, 255, 255, 255)


def _imagen_png(figura: Figure) -> bytes:
    bufer = io.BytesIO()
    figura.savefig(bufer, format="png", dpi=160, bbox_inches="tight", facecolor="white")
    datos = bufer.getvalue()
    bufer.close()
    return datos


def _sector(dibujo: ImageDraw.ImageDraw, centro: float, radio: float, grosor: float,
            desde: float, hasta: float, color: tuple) -> None:
    externo = radio + grosor / 2
    interno = radio - grosor / 2
    pasos = 240
    puntos = []
    for i in range(pasos + 1):
        angulo = math.radians(desde + (hasta - desde) * i / pasos)
        puntos.append((centro + externo * math.cos(angulo), centro + externo * math.sin(angulo)))
    for i in range(pasos, -1, -1):
        angulo = math.radians(desde + (hasta - desde) * i / pasos)
        puntos.append((centro + interno * math.cos(angulo), centro + interno * math.sin(angulo)))
    dibujo.polygon(puntos, fill=color)


def _extremo(dibujo: ImageDraw.ImageDraw, centro: float, radio: float, grosor: float,
             angulo: float, color: tuple) -> None:
    radianes = math.radians(angulo)
    px = centro + radio * math.cos(radianes)
    py = centro + radio * math.sin(radianes)
    mitad = grosor / 2
    dibujo.ellipse([px - mitad, py - mitad, px + mitad, py + mitad], fill=color)


def marca(lado: int = 512) -> Image.Image:
    escala = 4
    n = lado * escala
    imagen = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rounded_rectangle([0, 0, n - 1, n - 1], radius=int(n * 0.22), fill=FONDO_MARCA)

    centro = n / 2
    radio = n * 0.315
    grosor = n * 0.088

    _sector(dibujo, centro, radio, grosor, 0, 360, PISTA_MARCA)
    _sector(dibujo, centro, radio, grosor, -90, 180, CIAN_MARCA)
    _extremo(dibujo, centro, radio, grosor, -90, CIAN_MARCA)
    _extremo(dibujo, centro, radio, grosor, 180, CIAN_MARCA)

    punta = n * 0.052
    dibujo.ellipse([centro - punta, centro - punta, centro + punta, centro + punta], fill=BLANCO)

    return imagen.resize((lado, lado), Image.LANCZOS)


def logo_png(lado: int = 160) -> bytes:
    salida = io.BytesIO()
    marca(lado).save(salida, format="png", optimize=True)
    datos = salida.getvalue()
    salida.close()
    return datos


def dona_composicion(kg_grasa: Optional[float], kg_magra: Optional[float]) -> Optional[bytes]:
    if kg_grasa is None or kg_magra is None or (kg_grasa + kg_magra) <= 0:
        return None

    total = kg_grasa + kg_magra
    porcentaje = kg_grasa / total * 100

    figura = Figure(figsize=(3.4, 3.4))
    eje = figura.add_subplot(111)
    eje.pie(
        [kg_grasa, kg_magra],
        colors=[CIAN, CIAN_SUAVE],
        startangle=90,
        counterclock=False,
        wedgeprops={"width": 0.34, "edgecolor": "white", "linewidth": 2},
    )
    eje.text(0, 0.09, f"{porcentaje:.1f}%", ha="center", va="center",
             fontsize=21, fontweight="bold", color=TINTA)
    eje.text(0, -0.16, "masa grasa", ha="center", va="center", fontsize=8.5, color=GRIS)
    eje.axis("equal")
    return _imagen_png(figura)


def barra_imc(imc: Optional[float]) -> Optional[bytes]:
    if imc is None:
        return None

    figura = Figure(figsize=(6.8, 1.55))
    eje = figura.add_subplot(111)
    eje.set_xlim(11.5, 42.5)
    eje.set_ylim(0.0, 1.38)

    y_barra = 0.34
    alto_barra = 0.28

    segmentos = (
        (12.0, 18.5, "#bae6fd", "#0369a1", "Bajo peso"),
        (18.5, 25.0, "#0891b2", "#ffffff", "Normal"),
        (25.0, 30.0, "#f59e0b", "#ffffff", "Sobrepeso"),
        (30.0, 42.0, "#ef4444", "#ffffff", "Obesidad"),
    )

    for idx, (inicio, fin, color_fondo, color_txt, etiqueta) in enumerate(segmentos):
        ancho = fin - inicio
        caja = FancyBboxPatch(
            (inicio + 0.08, y_barra),
            ancho - 0.16,
            alto_barra,
            boxstyle="round,pad=0.0,rounding_size=0.08",
            facecolor=color_fondo,
            edgecolor="white",
            linewidth=1.2,
            mutation_aspect=0.14,
        )
        eje.add_patch(caja)
        eje.text(
            (inicio + fin) / 2,
            y_barra + alto_barra / 2,
            etiqueta,
            ha="center",
            va="center",
            fontsize=7.3,
            fontweight="bold",
            color=color_txt,
        )

    posicion = min(max(float(imc), 12.2), 41.8)
    y_top_barra = y_barra + alto_barra

    # Aguja vertical limpia únicamente sobre la barra (sin tocar el número)
    eje.plot(
        [posicion, posicion],
        [y_barra - 0.03, y_top_barra + 0.14],
        color="#0f172a",
        linewidth=2.0,
        zorder=4,
    )
    # Triángulo puntero justo encima de la barra
    eje.scatter(
        [posicion],
        [y_top_barra + 0.05],
        marker="v",
        s=36,
        color="#0f172a",
        zorder=5,
    )
    # Píldora flotante con el valor del IMC
    eje.text(
        posicion,
        y_top_barra + 0.24,
        f"{imc:.1f}",
        ha="center",
        va="bottom",
        fontsize=9.2,
        fontweight="bold",
        color="#ffffff",
        zorder=6,
        bbox=dict(
            boxstyle="round,pad=0.28,rounding_size=0.35",
            facecolor="#0f172a",
            edgecolor="#0891b2",
            linewidth=1.1,
        ),
    )

    # Marcas de corte inferiores alineadas
    cortes = [12, 18.5, 25, 30, 42]
    for c in cortes:
        eje.plot([c, c], [y_barra - 0.06, y_barra - 0.01], color="#94a3b8", linewidth=0.9)
        etq = f"{c:g}"
        eje.text(c, y_barra - 0.12, etq, ha="center", va="top", fontsize=7.2, color="#475569")

    eje.axis("off")
    return _imagen_png(figura)


def sin_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")