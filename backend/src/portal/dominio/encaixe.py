"""Regras de idade e de encaixe nas turmas."""

from collections.abc import Iterable
from datetime import date

from portal.dominio.entidades import Turma


def idade_em(nascimento: date, referencia: date) -> int:
    """Idade na data de corte. Quem nasceu depois dela conta como zero."""
    fez_aniversario = (referencia.month, referencia.day) >= (nascimento.month, nascimento.day)
    return max(0, referencia.year - nascimento.year - (not fez_aniversario))


def turmas_para(nascimento: date, corte: date, turmas: Iterable[Turma]) -> list[Turma]:
    idade = idade_em(nascimento, corte)
    return sorted((t for t in turmas if t.aceita_idade(idade)), key=lambda t: t.letra)
