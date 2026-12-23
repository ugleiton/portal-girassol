import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from pymongo import AsyncMongoClient, MongoClient
from pymongo.errors import PyMongoError

from portal.api.app import criar_app
from portal.aplicacao.servicos import montar_servicos
from portal.dominio.entidades import Perfil
from portal.infra.mongo.repositorio import criar_indices, montar_dados
from portal.infra.pdf.gerador import GeradorPdfWeasy
from portal.infra.seguranca import LimiteTentativasMongo

URL = os.getenv("MONGO_TESTE_URL", "mongodb://localhost:27018/?directConnection=true")
SENHA = "senha-inicial"


@pytest.fixture
def banco():
    cliente = MongoClient(URL, serverSelectionTimeoutMS=1500)
    try:
        cliente.admin.command("ping")
    except PyMongoError:
        if os.getenv("CI"):
            raise
        pytest.skip("MongoDB de teste fora do ar. Rode: docker compose up -d --wait mongo")
    nome = f"teste_{uuid4().hex[:8]}"
    yield cliente[nome]
    cliente.drop_database(nome)
    cliente.close()


class RelogioFalso:
    def __init__(self):
        self.valor = datetime(2027, 1, 20, 19, tzinfo=ZoneInfo("America/Sao_Paulo"))

    def agora(self):
        self.valor += timedelta(seconds=1)
        return self.valor

    def ir_para(self, *data):
        self.valor = datetime(*data, 19, tzinfo=ZoneInfo("America/Sao_Paulo"))


class CifradorFalso:
    def gerar(self, segredo):
        return f"cifrado:{segredo[::-1]}"

    def confere(self, segredo, cifrado):
        return cifrado == self.gerar(segredo)


class PdfFalso(GeradorPdfWeasy):
    """Devolve o HTML, para conferir o conteúdo sem renderizar."""

    def gerar(self, modelo, contexto):
        return self.montar_html(modelo, contexto).encode()


class Portal:
    """Cada pessoa usa o próprio navegador (cliente HTTP)."""

    def __init__(self, cliente, relogio, banco):
        self.app, self.relogio, self.banco = cliente.app, relogio, banco
        self._laco = cliente.portal

    def navegador(self):
        n = TestClient(self.app)
        n.portal = self._laco  # o cliente do MongoDB só funciona em um event loop
        return n

    def equipe(self, celular, senha="senha-nova-1"):
        n = self.navegador()
        ok(n.post("/api/acesso/equipe", json={"celular": celular, "senha": SENHA}))
        ok(n.post("/api/acesso/senha", json={"atual": SENHA, "nova": senha}))
        return n

    def equipe_novamente(self, celular="64900000100", senha="senha-nova-1"):
        n = self.navegador()
        ok(n.post("/api/acesso/equipe", json={"celular": celular, "senha": senha}))
        return n

    def pai(self, celular, cpf):
        n = self.navegador()
        ok(n.post("/api/acesso/responsavel", json={"celular": celular, "cpf": cpf}))
        return n


def ok(resposta):
    assert resposta.is_success, (resposta.status_code, resposta.text)
    return resposta.json() if resposta.content else None


@pytest.fixture
def portal(banco):
    relogio = RelogioFalso()

    @asynccontextmanager
    async def ciclo(app):
        async with AsyncMongoClient(URL) as cliente:
            await criar_indices(cliente[banco.name])
            servicos = montar_servicos(
                montar_dados(cliente, banco.name),
                relogio,
                CifradorFalso(),
                LimiteTentativasMongo(cliente[banco.name]),
                PdfFalso(),
            )
            await servicos.acesso.criar_membro(
                None, "Gil Gestor", "64900000100", [Perfil.GESTOR], SENHA
            )
            app.state.mongo, app.state.servicos = cliente, servicos
            app.state.cookie_seguro = False
            app.state.gerar_qrcode = lambda: b"<svg/>"
            yield

    app = criar_app(ciclo)
    with TestClient(app) as cliente:
        yield Portal(cliente, relogio, banco)


@pytest.fixture
def gestor(portal):
    return portal.equipe("64900000100")


@pytest.fixture
def periodo(gestor):
    """Período de 2027 com inscrições abertas em janeiro e três turmas."""
    p = ok(
        gestor.post(
            "/api/periodos",
            json={
                "nome": "2027",
                "inicio": "2027-02-01",
                "fim": "2027-11-30",
                "inscricoes_de": "2027-01-10",
                "inscricoes_ate": "2027-01-31",
                "termo_texto": "Comunicado",
            },
        )
    )
    for letra, faixa, minima, maxima in (
        ("B", "3-4", 3, 4),
        ("C", "5-6", 5, 6),
        ("D", "7-8", 7, 8),
    ):
        dados = {"letra": letra, "faixa": faixa, "idade_minima": minima, "idade_maxima": maxima}
        ok(gestor.post(f"/api/periodos/{p['id']}/turmas", json=dados))
    p["turmas"] = {t["letra"]: t for t in ok(gestor.get(f"/api/periodos/{p['id']}/turmas"))}
    return p


CPF_CLARA, CPF_DAVI = "529.982.247-25", "111.444.777-35"


@pytest.fixture
def clara(portal, periodo):
    n = portal.navegador()
    dados = {"nome": "Clara Moreira", "celular": "(64) 90000-0001", "cpf": CPF_CLARA}
    ok(n.post("/api/acesso/cadastro", json=dados))
    return n


def incluir_filho(navegador, nome="Bia Moreira", nascimento="2019-05-14", **extras):
    dados = {"nome": nome, "nascimento": nascimento, **extras}
    return ok(navegador.post("/api/meus/filhos", json=dados))["id"]


def inscrever(navegador, periodo, *filhos, camiseta="8 anos"):
    return navegador.post(
        "/api/meus/inscricoes",
        json={
            "periodo_id": periodo["id"],
            "criancas": [{"crianca_id": f, "camiseta": camiseta} for f in filhos],
            "aceite": True,
        },
    )
