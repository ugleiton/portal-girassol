"""Gera os impressos a partir de modelos HTML."""

import math
from datetime import time
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

PASTA = Path(__file__).parent


def hora(valor: time | None) -> str:
    if valor is None:
        return ""
    return f"{valor.hour}h{valor.minute:02d}" if valor.minute else f"{valor.hour}h"


def celular(numero: str | None) -> str:
    return f"({numero[:2]}) {numero[2:7]}-{numero[7:]}" if numero and len(numero) == 11 else ""


def girassol() -> Markup:
    def petalas(raio: int, cor: str, giro: float) -> str:
        return "".join(
            f'<path d="M0-62C-34-100-26-{raio - 25} 0-{raio}C26-{raio - 25} 34-100 0-62Z" '
            f'fill="{cor}" transform="rotate({i * 22.5 + giro})"/>'
            for i in range(16)
        )

    sementes = "".join(
        f'<circle cx="{5.9 * math.sqrt(i) * math.cos(i * 2.39996):.1f}" '
        f'cy="{5.9 * math.sqrt(i) * math.sin(i * 2.39996):.1f}" r="2.5" '
        f'fill="{"#8a5a22" if i < 60 else "#c98a2b"}"/>'
        for i in range(150)
    )
    return Markup(  # noqa: S704 - só números e cores fixas
        '<svg class="flor" viewBox="-200 -200 400 400" xmlns="http://www.w3.org/2000/svg">'
        + petalas(192, "#e08a00", 11)
        + petalas(182, "#fff0a8", 0)
        + petalas(165, "#ffdc5e", 5)
        + '<circle r="80" fill="#5a3414"/>'
        + sementes
        + "</svg>"
    )


class GeradorPdfWeasy:
    def __init__(self) -> None:
        self._modelos = Environment(
            loader=FileSystemLoader(PASTA / "modelos"),
            autoescape=True,
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._modelos.filters.update(hora=hora, celular=celular)
        self._modelos.globals["girassol"] = girassol

    def montar_html(self, modelo: str, contexto: dict) -> str:
        return self._modelos.get_template(f"{modelo}.html").render(**contexto)

    def gerar(self, modelo: str, contexto: dict) -> bytes:
        # Import tardio: o WeasyPrint precisa de bibliotecas do sistema (Pango).
        from weasyprint import HTML

        html = self.montar_html(modelo, contexto)
        return HTML(string=html, base_url=str(PASTA)).write_pdf()
