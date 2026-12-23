"""Garante que as dependências apontam para dentro."""

import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).parents[1] / "src" / "portal"
PROIBIDOS = {
    "dominio": ("portal.aplicacao", "portal.infra", "portal.api", "fastapi", "pymongo", "pydantic"),
    "aplicacao": ("portal.infra", "portal.api", "fastapi", "pymongo", "pydantic", "openpyxl"),
    "infra": ("portal.api", "fastapi"),
    "api": ("portal.infra",),
}


def importados(arquivo: Path) -> set[str]:
    nomes = set()
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            nomes |= {a.name for a in no.names}
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes.add(no.module)
    return nomes


@pytest.mark.parametrize("camada", PROIBIDOS)
def test_camada_nao_importa_o_que_esta_fora(camada):
    violacoes = [
        f"{arquivo.relative_to(RAIZ)}: {nome}"
        for arquivo in (RAIZ / camada).rglob("*.py")
        for nome in importados(arquivo)
        if nome.startswith(PROIBIDOS[camada])
    ]
    assert violacoes == []
