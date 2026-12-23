"""Plano de aula, cronograma e lista da turma em PDF."""

from itertools import groupby

from portal.aplicacao.base import CasosDeUso, Usuario
from portal.aplicacao.planejamento import Planejamento
from portal.aplicacao.portas import Dados, GeradorPdf, Relogio
from portal.aplicacao.sala import Sala
from portal.dominio.erros import RegraViolada

MESES = (
    "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro"
).split()
DIAS = ("segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo").split()


class Impressos(CasosDeUso):
    def __init__(
        self, dados: Dados, relogio: Relogio, pdf: GeradorPdf, plan: Planejamento, sala: Sala
    ) -> None:
        super().__init__(dados, relogio)
        self.pdf, self.planejamento, self.sala = pdf, plan, sala

    async def plano(self, quem: Usuario, id: str, economico: bool = False) -> bytes:
        v = await self.planejamento.ver_plano(quem, id)
        # O impresso avisa que há restrições, sem dizer de quem: a folha circula.
        restricoes = False
        inscricoes = await self.dados.inscricoes.listar(turma_id=v.plano.turma_id)
        for c in await self.dados.criancas.listar(id={i.crianca_id for i in inscricoes}):
            restricoes = restricoes or bool(c.restricoes)
        return self.pdf.gerar(
            "plano",
            {
                "v": v,
                "dia": DIAS[v.data.weekday()] if v.data else "",
                "restricoes": restricoes,
                "economico": economico,
            },
        )

    async def cronograma(
        self, quem: Usuario, turma_id: str, meses: set[int] | None = None, economico: bool = False
    ) -> bytes:
        v = await self.planejamento.ver_cronograma(quem, turma_id)
        encontros = [
            e for e in v.encontros if not e.cancelado and (not meses or e.data.month in meses)
        ]
        if not encontros:
            raise RegraViolada("Não há encontros para imprimir.")
        grupos = groupby(encontros, key=lambda e: (e.data.year, e.data.month))
        por_mes = [(MESES[mes - 1], list(itens)) for (_, mes), itens in grupos]
        turma = await self.turma_permitida(quem, turma_id)
        equipe = await self.dados.equipe.listar(id=set(turma.instrutores_ids))
        return self.pdf.gerar(
            "cronograma",
            {
                "v": v,
                "meses": por_mes,
                "instrutores": ", ".join(m.nome for m in equipe),
                "economico": economico,
            },
        )

    async def lista(
        self,
        quem: Usuario,
        turma_id: str,
        completa: bool,
        encontro_id: str | None = None,
        economico: bool = False,
    ) -> bytes:
        turma = await self.turma_permitida(quem, turma_id)
        alunos = await self.sala.alunos(quem, turma_id)
        periodo = await self.dados.periodos.obter(turma.periodo_id)
        data = None
        if encontro_id:
            data = (await self.sala.encontro(turma_id, encontro_id))[1].data
        if completa:
            await self.registrar(quem, "lista completa impressa", turma_id, turma.nome)
        return self.pdf.gerar(
            "lista",
            {
                "turma": turma.nome,
                "periodo": periodo.nome if periodo else "",
                "alunos": alunos,
                "data": data,
                "completa": completa,
                "economico": economico,
            },
        )
