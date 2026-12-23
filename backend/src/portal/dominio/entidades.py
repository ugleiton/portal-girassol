"""Entidades do portal. Não dependem de banco nem de framework."""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum


class AcessoResponsavel(StrEnum):
    PENDENTE = "pendente"  # ainda não registrou o CPF
    ATIVO = "ativo"
    BLOQUEADO = "bloqueado"


class StatusInscricao(StrEnum):
    ENVIADA = "enviada"
    ENCAIXADA = "encaixada"
    ESPERA = "espera"
    CANCELADA = "cancelada"


@dataclass
class Responsavel:
    id: str
    nome: str
    celular: str | None
    outros_celulares: list[str] = field(default_factory=list)
    acesso: AcessoResponsavel = AcessoResponsavel.PENDENTE
    conferir: list[str] = field(default_factory=list)


@dataclass
class Crianca:
    id: str
    nome: str
    nascimento: date | None
    responsaveis_ids: list[str]
    restricoes: str = ""
    observacoes: str = ""
    conferir: list[str] = field(default_factory=list)
    ativa: bool = True


@dataclass
class Periodo:
    id: str
    nome: str
    inicio: date
    fim: date
    data_corte_idade: date

    def __post_init__(self) -> None:
        if self.fim < self.inicio:
            raise ValueError("O período termina antes de começar.")


@dataclass
class Turma:
    """Uma turma do período, no padrão "B - 3-4"."""

    id: str
    periodo_id: str
    letra: str
    faixa: str
    idade_minima: int
    idade_maxima: int
    vagas: int | None = None  # None: sem limite
    instrutores_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not 0 <= self.idade_minima <= self.idade_maxima:
            raise ValueError("Faixa de idade inválida.")
        if self.vagas is not None and self.vagas < 1:
            raise ValueError("Informe ao menos uma vaga ou deixe sem limite.")

    @property
    def nome(self) -> str:
        return f"{self.letra} - {self.faixa}"

    def aceita_idade(self, idade: int) -> bool:
        return self.idade_minima <= idade <= self.idade_maxima


@dataclass
class Inscricao:
    """Único lugar que diz em que turma a criança está no período."""

    id: str
    crianca_id: str
    periodo_id: str
    responsavel_id: str | None
    status: StatusInscricao
    turma_id: str | None = None
    turma_sugerida_id: str | None = None
    camiseta: str | None = None
    enviada_em: datetime | None = None
    termo_aceito: bool = False

    def __post_init__(self) -> None:
        if (self.status == StatusInscricao.ENCAIXADA) != (self.turma_id is not None):
            raise ValueError("Só a inscrição encaixada tem turma, e ela precisa ter uma.")
