"""Entidades do portal. Não dependem de banco nem de framework."""

from dataclasses import dataclass, field
from datetime import date, datetime, time
from enum import StrEnum

from portal.dominio.erros import RegraViolada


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
    cpf_hash: str | None = None
    cpf_final: str | None = None
    primeiro_acesso_em: datetime | None = None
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
    inscricoes_de: date | None = None
    inscricoes_ate: date | None = None
    termo_texto: str = ""
    termo_versao: int = 1
    convite_link: str = ""  # por exemplo, o grupo do WhatsApp; só aparece a quem se inscreveu
    convite_mensagem: str = ""

    def __post_init__(self) -> None:
        if self.convite_link and not self.convite_link.startswith("https://"):
            raise RegraViolada("O link do convite precisa começar com https://")
        if self.convite_mensagem and not self.convite_link:
            raise RegraViolada("Informe o link do convite.")
        if self.fim < self.inicio:
            raise RegraViolada("O período termina antes de começar.")
        if self.inscricoes_de and self.inscricoes_ate and self.inscricoes_ate < self.inscricoes_de:
            raise RegraViolada("As inscrições terminam antes de começar.")

    def aberto_em(self, dia: date) -> bool:
        if not self.inscricoes_de or not self.inscricoes_ate:
            return False
        return self.inscricoes_de <= dia <= self.inscricoes_ate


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
    publicada: bool = False

    def __post_init__(self) -> None:
        if not 0 <= self.idade_minima <= self.idade_maxima:
            raise RegraViolada("Faixa de idade inválida.")
        if self.vagas is not None and self.vagas < 1:
            raise RegraViolada("Informe ao menos uma vaga ou deixe sem limite.")

    @property
    def nome(self) -> str:
        return f"{self.letra} - {self.faixa}"

    def aceita_idade(self, idade: int) -> bool:
        return self.idade_minima <= idade <= self.idade_maxima


class ModoEncaixe(StrEnum):
    PLANILHA = "planilha"
    AUTOMATICO = "automatico"
    MANUAL = "manual"


@dataclass
class Encaixe:
    modo: ModoEncaixe
    por: str | None = None
    em: datetime | None = None
    motivo: str = ""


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
    termo_versao: int | None = None
    encaixe: "Encaixe | None" = None

    def __post_init__(self) -> None:
        if (self.status == StatusInscricao.ENCAIXADA) != (self.turma_id is not None):
            raise RegraViolada("Só a inscrição encaixada tem turma, e ela precisa ter uma.")

    def encaixar(self, turma_id: str, encaixe: Encaixe) -> None:
        self.turma_id, self.status, self.encaixe = turma_id, StatusInscricao.ENCAIXADA, encaixe

    def retirar(self, status: StatusInscricao) -> None:
        self.turma_id, self.status, self.encaixe = None, status, None


class Perfil(StrEnum):
    GESTOR = "gestor"
    INSTRUTOR = "instrutor"


@dataclass
class Membro:
    """Pessoa da equipe."""

    id: str
    nome: str
    celular: str
    senha_hash: str
    perfis: list[Perfil]
    ativo: bool = True
    trocar_senha: bool = True

    def __post_init__(self) -> None:
        if not self.perfis:
            raise RegraViolada("Escolha ao menos um perfil.")


@dataclass
class PedidoVinculo:
    """Responsável cadastrou uma criança que já existe com outra família."""

    id: str
    responsavel_id: str
    crianca_id: str
    nome_informado: str
    criado_em: datetime


@dataclass
class Tema:
    id: str
    titulo: str
    descricao: str = ""
    idade_sugerida: str = ""
    links: list[str] = field(default_factory=list)
    arquivado: bool = False


class TipoEncontro(StrEnum):
    AULA = "aula"
    OFICINA = "oficina"


@dataclass
class Encontro:
    id: str
    data: date
    inicio: time
    fim: time
    tipo: TipoEncontro
    tema_id: str
    cancelado: bool = False

    def __post_init__(self) -> None:
        if self.fim <= self.inicio:
            raise RegraViolada(f"Em {self.data:%d/%m}, o término precisa ser depois do início.")

    @property
    def minutos(self) -> int:
        return (self.fim.hour - self.inicio.hour) * 60 + self.fim.minute - self.inicio.minute


@dataclass
class Cronograma:
    id: str
    turma_id: str
    periodo_id: str
    encontros: list[Encontro] = field(default_factory=list)
    publicado: bool = False
    copiado_de: str | None = None

    def definir(self, encontros: list[Encontro], periodo: Periodo) -> None:
        ordenados = sorted(encontros, key=lambda e: (e.data, e.inicio))
        for encontro in ordenados:
            if not periodo.inicio <= encontro.data <= periodo.fim:
                raise RegraViolada(f"{encontro.data:%d/%m/%Y} está fora do período {periodo.nome}.")
        ativos = [e for e in ordenados if not e.cancelado]
        for antes, depois in zip(ativos, ativos[1:], strict=False):
            if antes.data == depois.data and depois.inicio < antes.fim:
                raise RegraViolada(f"Há dois encontros no mesmo horário em {antes.data:%d/%m}.")
        self.encontros = ordenados


class Situacao(StrEnum):
    PRESENTE = "presente"
    FALTA = "falta"
    JUSTIFICADA = "justificada"


@dataclass
class Presenca:
    crianca_id: str
    situacao: Situacao


@dataclass
class Chamada:
    id: str
    turma_id: str
    encontro_id: str
    presencas: list[Presenca]
    feita_por: str
    feita_em: datetime


class StatusPlano(StrEnum):
    RASCUNHO = "rascunho"
    PRONTO = "pronto"


@dataclass
class Momento:
    titulo: str
    minutos: int
    descricao: str = ""


@dataclass
class PlanoAula:
    id: str
    tema_id: str
    turma_id: str
    encontro_id: str
    autor_id: str
    objetivo: str = ""
    momentos: list[Momento] = field(default_factory=list)
    materiais: list[str] = field(default_factory=list)
    observacoes: str = ""
    status: StatusPlano = StatusPlano.RASCUNHO
    copiado_de: str | None = None

    def __post_init__(self) -> None:
        if self.status == StatusPlano.PRONTO and not (self.objetivo.strip() and self.momentos):
            raise RegraViolada("Para marcar como pronto, informe o objetivo e ao menos um momento.")


@dataclass
class Sessao:
    id: str  # hash do token; o token em si só existe no navegador
    usuario_id: str
    tipo: str
    expira_em: datetime


@dataclass
class Historico:
    id: str
    quando: datetime
    quem_id: str
    quem: str
    acao: str
    alvo_id: str
    detalhe: str = ""
