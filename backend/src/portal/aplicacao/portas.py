"""O que os casos de uso precisam do mundo externo."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Protocol

from portal.dominio.entidades import Crianca, Inscricao, Periodo, Responsavel, Turma


@dataclass(frozen=True)
class RegistroPlanilha:
    """Uma criança em uma linha da planilha."""

    ano: int
    linha: int
    tratado: bool  # veio da aba "Formatado", já revisada
    crianca: str
    nascimento: date | None
    nascimento_original: str
    responsavel: str
    celular: str
    grupo: str | None = None
    camiseta: str | None = None
    restricoes: str = ""
    observacoes: str = ""
    aceite: bool = False
    enviado_em: datetime | None = None
    irmaos_na_linha: int = 0


@dataclass(frozen=True)
class GrupoPlanilha:
    idade_minima: int
    nome: str


@dataclass
class PlanilhaAno:
    ano: int
    grupos: list[GrupoPlanilha]
    registros: list[RegistroPlanilha]
    avisos: list[str] = field(default_factory=list)


@dataclass
class Cadastros:
    responsaveis: list[Responsavel] = field(default_factory=list)
    criancas: list[Crianca] = field(default_factory=list)
    periodos: list[Periodo] = field(default_factory=list)
    turmas: list[Turma] = field(default_factory=list)
    inscricoes: list[Inscricao] = field(default_factory=list)


class RepositorioCadastros(Protocol):
    async def incluir_novos(self, cadastros: Cadastros) -> dict[str, int]:
        """Inclui o que não existe, sem alterar o que já está gravado.

        Tudo ou nada. Devolve quantos itens entraram em cada coleção.
        """
        ...
