"""Apoio comum aos casos de uso."""

from dataclasses import dataclass, field
from datetime import date
from uuid import uuid4

from portal.aplicacao.portas import Dados, Relogio
from portal.dominio.entidades import Historico, Perfil, Turma
from portal.dominio.erros import NaoEncontrado, SemPermissao


@dataclass(frozen=True)
class Usuario:
    id: str
    nome: str
    tipo: str  # "responsavel" ou "equipe"
    perfis: list[Perfil] = field(default_factory=list)
    trocar_senha: bool = False

    @property
    def gestor(self) -> bool:
        return self.tipo == "equipe" and Perfil.GESTOR in self.perfis

    @property
    def instrutor(self) -> bool:
        return self.tipo == "equipe" and Perfil.INSTRUTOR in self.perfis


def novo_uuid() -> str:
    return str(uuid4())


def achado[T](entidade: T | None, nome: str) -> T:
    if entidade is None:
        raise NaoEncontrado(f"{nome}: não encontramos esse registro.")
    return entidade


class CasosDeUso:
    def __init__(self, dados: Dados, relogio: Relogio) -> None:
        self.dados = dados
        self.relogio = relogio

    @property
    def hoje(self) -> date:
        return self.relogio.agora().date()

    def exigir_gestor(self, quem: Usuario) -> None:
        if not quem.gestor:
            raise SemPermissao("Só a gestão pode fazer isso.")

    def exigir_equipe(self, quem: Usuario) -> None:
        if not (quem.gestor or quem.instrutor):
            raise SemPermissao("Área restrita à equipe.")

    def exigir_responsavel(self, quem: Usuario) -> None:
        if quem.tipo != "responsavel":
            raise SemPermissao("Área dos responsáveis.")

    async def turma_permitida(self, quem: Usuario, turma_id: str) -> Turma:
        """O instrutor alcança só as turmas publicadas em que foi colocado."""
        self.exigir_equipe(quem)
        turma = achado(await self.dados.turmas.obter(turma_id), "Turma")
        if not quem.gestor and not (turma.publicada and quem.id in turma.instrutores_ids):
            raise SemPermissao("Você não tem acesso a essa turma.")
        return turma

    async def registrar(self, quem: Usuario, acao: str, alvo_id: str, detalhe: str = "") -> None:
        await self.dados.historico.salvar(
            Historico(novo_uuid(), self.relogio.agora(), quem.id, quem.nome, acao, alvo_id, detalhe)
        )
