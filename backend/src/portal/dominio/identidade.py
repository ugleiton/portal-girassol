"""Decide se dois registros digitados à mão falam da mesma criança."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from difflib import SequenceMatcher

from portal.dominio.valores import chave_texto


@dataclass(frozen=True)
class Identificacao:
    nome: str
    nascimento: date | None
    celulares: Collection[str] = ()


def parecido(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def celulares_proximos(a: Collection[str], b: Collection[str]) -> bool:
    """Iguais ou com um dígito trocado."""
    return any(
        len(x) == len(y) and sum(c != d for c, d in zip(x, y, strict=True)) <= 1
        for x in a
        for y in b
    )


def _nomes_equivalentes(a: list[str], b: list[str]) -> bool:
    """Todo termo do nome menor tem um parecido no maior ("Moreria" e "Moreira")."""
    menor, maior = sorted((a, b), key=len)
    return len(menor) >= 2 and all(max(parecido(p, q) for q in maior) >= 0.7 for p in menor)


def semelhanca(a: Identificacao, b: Identificacao) -> float:
    """Zero quando são crianças diferentes; senão, quanto maior, mais certo."""
    nome_a, nome_b = chave_texto(a.nome), chave_texto(b.nome)
    if not nome_a or not nome_b:
        return 0
    termos_a, termos_b = nome_a.split(), nome_b.split()
    mesma_data = a.nascimento is not None and a.nascimento == b.nascimento
    mesmo_contato = celulares_proximos(a.celulares, b.celulares)
    if nome_a == nome_b and (mesma_data or mesmo_contato):
        return 3
    if parecido(termos_a[0], termos_b[0]) < 0.8:
        return 0
    if mesma_data and (mesmo_contato or _nomes_equivalentes(termos_a, termos_b)):
        return 1 + parecido(nome_a, nome_b)
    if mesmo_contato and _nomes_equivalentes(termos_a, termos_b):
        return parecido(nome_a, nome_b)
    return 0
