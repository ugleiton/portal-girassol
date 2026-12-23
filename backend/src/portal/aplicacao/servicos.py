"""Reúne os casos de uso já ligados às portas."""

from dataclasses import dataclass

from portal.aplicacao.acesso import Acesso
from portal.aplicacao.familia import Familia
from portal.aplicacao.gestao import Gestao
from portal.aplicacao.impressos import Impressos
from portal.aplicacao.planejamento import Planejamento
from portal.aplicacao.portas import Cifrador, Dados, GeradorPdf, LimiteTentativas, Relogio
from portal.aplicacao.sala import Sala


@dataclass
class Servicos:
    acesso: Acesso
    familia: Familia
    gestao: Gestao
    sala: Sala
    planejamento: Planejamento
    impressos: Impressos


def montar_servicos(
    dados: Dados,
    relogio: Relogio,
    cifrador: Cifrador,
    limite: LimiteTentativas,
    pdf: GeradorPdf,
) -> Servicos:
    sala = Sala(dados, relogio)
    planejamento = Planejamento(dados, relogio)
    return Servicos(
        acesso=Acesso(dados, relogio, cifrador, limite),
        familia=Familia(dados, relogio),
        gestao=Gestao(dados, relogio),
        sala=sala,
        planejamento=planejamento,
        impressos=Impressos(dados, relogio, pdf, planejamento, sala),
    )
