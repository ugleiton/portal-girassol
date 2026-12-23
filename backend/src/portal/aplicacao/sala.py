"""A turma no dia a dia: lista, chamada e frequência."""

from collections import Counter
from dataclasses import dataclass

from portal.aplicacao.base import CasosDeUso, Usuario, novo_uuid
from portal.dominio.encaixe import idade_em
from portal.dominio.entidades import (
    Chamada,
    Cronograma,
    Encontro,
    Presenca,
    Situacao,
    StatusInscricao,
    Turma,
)
from portal.dominio.erros import NaoEncontrado, RegraViolada
from portal.dominio.valores import chave_texto


@dataclass
class TurmaVista:
    id: str
    nome: str
    periodo: str
    criancas: int
    instrutores: list[str]


@dataclass
class ContatoVista:
    nome: str
    celular: str | None


@dataclass
class AlunoVista:
    id: str
    nome: str
    idade: int | None
    responsaveis: list[ContatoVista]
    restricoes: str
    observacoes: str


@dataclass
class ChamadaVista:
    feita: bool
    presencas: dict[str, Situacao]


@dataclass
class FrequenciaVista:
    crianca_id: str
    nome: str
    presente: int
    falta: int
    justificada: int


class Sala(CasosDeUso):
    async def minhas_turmas(self, quem: Usuario) -> list[TurmaVista]:
        self.exigir_equipe(quem)
        turmas = (
            await self.dados.turmas.listar()
            if quem.gestor
            else await self.dados.turmas.listar(instrutores_ids=quem.id, publicada=True)
        )
        periodos = {p.id: p for p in await self.dados.periodos.listar()}
        nomes = {m.id: m.nome for m in await self.dados.equipe.listar()}
        ocupacao = Counter(
            i.turma_id for i in await self.dados.inscricoes.listar(turma_id={t.id for t in turmas})
        )
        turmas.sort(key=lambda t: t.letra)
        turmas.sort(key=lambda t: periodos[t.periodo_id].inicio, reverse=True)
        return [
            TurmaVista(
                t.id,
                t.nome,
                periodos[t.periodo_id].nome,
                ocupacao[t.id],
                [nomes[i] for i in t.instrutores_ids if i in nomes],
            )
            for t in turmas
        ]

    async def alunos(self, quem: Usuario, turma_id: str) -> list[AlunoVista]:
        await self.turma_permitida(quem, turma_id)
        inscricoes = await self.dados.inscricoes.listar(
            turma_id=turma_id, status=StatusInscricao.ENCAIXADA
        )
        criancas = await self.dados.criancas.listar(
            id={i.crianca_id for i in inscricoes}, ativa=True
        )
        ids = {r for c in criancas for r in c.responsaveis_ids}
        responsaveis = {r.id: r for r in await self.dados.responsaveis.listar(id=ids)}
        return [
            AlunoVista(
                c.id,
                c.nome,
                idade_em(c.nascimento, self.hoje) if c.nascimento else None,
                [
                    ContatoVista(responsaveis[r].nome, responsaveis[r].celular)
                    for r in c.responsaveis_ids
                    if r in responsaveis
                ],
                c.restricoes,
                c.observacoes,
            )
            for c in sorted(criancas, key=lambda c: chave_texto(c.nome))
        ]

    async def encontro(self, turma_id: str, encontro_id: str) -> tuple[Cronograma, Encontro]:
        for cronograma in await self.dados.cronogramas.listar(turma_id=turma_id):
            for encontro in cronograma.encontros:
                if encontro.id == encontro_id:
                    return cronograma, encontro
        raise NaoEncontrado("Encontro: não encontramos essa data no cronograma.")

    async def ver_chamada(self, quem: Usuario, turma_id: str, encontro_id: str) -> ChamadaVista:
        await self.turma_permitida(quem, turma_id)
        await self.encontro(turma_id, encontro_id)
        chamada = await self._chamada(encontro_id)
        presencas = {p.crianca_id: p.situacao for p in chamada.presencas} if chamada else {}
        return ChamadaVista(chamada is not None, presencas)

    async def salvar_chamada(
        self, quem: Usuario, turma_id: str, encontro_id: str, situacoes: dict[str, Situacao]
    ) -> None:
        turma: Turma = await self.turma_permitida(quem, turma_id)
        _, encontro = await self.encontro(turma_id, encontro_id)
        if encontro.cancelado:
            raise RegraViolada("Esse encontro foi cancelado.")
        if encontro.data > self.hoje:
            raise RegraViolada("A chamada só pode ser feita a partir do dia do encontro.")
        alunos = {a.id for a in await self.alunos(quem, turma_id)}
        if set(situacoes) != alunos:
            raise RegraViolada("A lista da turma mudou. Recarregue a página e confira a chamada.")
        chamada = await self._chamada(encontro_id)
        # Quem já saiu da turma mantém a presença registrada na época.
        antigas = [p for p in chamada.presencas if p.crianca_id not in alunos] if chamada else []
        await self.dados.chamadas.salvar(
            Chamada(
                chamada.id if chamada else novo_uuid(),
                turma_id,
                encontro_id,
                [*(Presenca(c, s) for c, s in situacoes.items()), *antigas],
                quem.id,
                self.relogio.agora(),
            )
        )
        acao = "chamada alterada" if chamada else "chamada feita"
        await self.registrar(quem, acao, encontro_id, f"{turma.nome}, {encontro.data:%d/%m/%Y}")

    async def frequencia(self, quem: Usuario, turma_id: str) -> list[FrequenciaVista]:
        """Conta só as chamadas em que a criança já estava na turma."""
        alunos = await self.alunos(quem, turma_id)
        contagem = Counter(
            (p.crianca_id, p.situacao)
            for c in await self.dados.chamadas.listar(turma_id=turma_id)
            for p in c.presencas
        )
        return [
            FrequenciaVista(a.id, a.nome, *(contagem[a.id, s] for s in Situacao)) for a in alunos
        ]

    async def _chamada(self, encontro_id: str) -> Chamada | None:
        return next(iter(await self.dados.chamadas.listar(encontro_id=encontro_id)), None)
