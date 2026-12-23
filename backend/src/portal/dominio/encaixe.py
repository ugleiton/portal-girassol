"""Regras de idade e de encaixe nas turmas."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date

from portal.dominio.entidades import Turma


def idade_em(nascimento: date, referencia: date) -> int:
    """Idade na data de corte. Quem nasceu depois dela conta como zero."""
    fez_aniversario = (referencia.month, referencia.day) >= (nascimento.month, nascimento.day)
    return max(0, referencia.year - nascimento.year - (not fez_aniversario))


def turmas_para(nascimento: date, corte: date, turmas: Iterable[Turma]) -> list[Turma]:
    idade = idade_em(nascimento, corte)
    return sorted((t for t in turmas if t.aceita_idade(idade)), key=lambda t: t.letra)


@dataclass(frozen=True)
class Proposta:
    inscricao_id: str
    turma_id: str | None
    motivo: str = ""


def propor_encaixe(
    pendentes: Iterable[tuple[str, date | None]],
    turmas: list[Turma],
    ocupacao: Mapping[str, int],
    corte: date,
) -> list[Proposta]:
    """Propõe uma turma para cada inscrição, na ordem recebida, respeitando as vagas."""
    ocupadas = dict(ocupacao)

    def livres(turma: Turma) -> float:
        return float("inf") if turma.vagas is None else turma.vagas - ocupadas.get(turma.id, 0)

    propostas = []
    for inscricao_id, nascimento in pendentes:
        if nascimento is None:
            propostas.append(Proposta(inscricao_id, None, "Conferir a data de nascimento"))
            continue
        possiveis = turmas_para(nascimento, corte, turmas)
        com_vaga = [t for t in possiveis if livres(t) > 0]
        if not com_vaga:
            idade = idade_em(nascimento, corte)
            motivo = "Turma lotada" if possiveis else f"Nenhuma turma para {idade} anos"
            propostas.append(Proposta(inscricao_id, None, motivo))
            continue
        # Mais vagas livres primeiro; em empate, a turma com menos crianças.
        turma = max(com_vaga, key=lambda t: (livres(t), -ocupadas.get(t.id, 0)))
        ocupadas[turma.id] = ocupadas.get(turma.id, 0) + 1
        propostas.append(Proposta(inscricao_id, turma.id))
    return propostas
