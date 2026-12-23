"""O que os casos de uso precisam do mundo externo."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Protocol

from portal.dominio.entidades import (
    Chamada,
    Crianca,
    Cronograma,
    Historico,
    Inscricao,
    Membro,
    PedidoVinculo,
    Periodo,
    PlanoAula,
    Responsavel,
    Sessao,
    Tema,
    Turma,
)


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


class Repositorio[T](Protocol):
    async def obter(self, id: str) -> T | None: ...

    async def listar(self, **filtro: object) -> list[T]:
        """Filtra por igualdade. Conjunto significa "um destes"; campo de lista, "contém"."""
        ...

    async def salvar(self, entidade: T) -> None:
        """Inclui ou altera. Levanta Conflito se repetir um valor único."""
        ...

    async def salvar_se(self, entidade: T, **condicao: object) -> bool:
        """Altera só se o gravado ainda atender à condição."""
        ...

    async def apagar(self, **filtro: object) -> None: ...


@dataclass
class Dados:
    responsaveis: Repositorio[Responsavel]
    criancas: Repositorio[Crianca]
    periodos: Repositorio[Periodo]
    turmas: Repositorio[Turma]
    inscricoes: Repositorio[Inscricao]
    equipe: Repositorio[Membro]
    vinculos: Repositorio[PedidoVinculo]
    temas: Repositorio[Tema]
    cronogramas: Repositorio[Cronograma]
    chamadas: Repositorio[Chamada]
    planos: Repositorio[PlanoAula]
    sessoes: Repositorio[Sessao]
    historico: Repositorio[Historico]


class Relogio(Protocol):
    def agora(self) -> datetime: ...


class Cifrador(Protocol):
    def gerar(self, segredo: str) -> str: ...

    def confere(self, segredo: str, cifrado: str) -> bool: ...


class LimiteTentativas(Protocol):
    async def falhas(self, chave: str) -> int: ...

    async def registrar(self, chave: str) -> None: ...

    async def limpar(self, chave: str) -> None: ...


class GeradorPdf(Protocol):
    def gerar(self, modelo: str, contexto: dict) -> bytes: ...
