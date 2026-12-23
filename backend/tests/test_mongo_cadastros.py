import asyncio
import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient, MongoClient
from pymongo.errors import PyMongoError

from portal.infra.mongo.cadastros import RepositorioCadastrosMongo
from tests.test_importacao import registro, simular

URL = os.getenv("MONGO_TESTE_URL", "mongodb://localhost:27018/?directConnection=true")


@pytest.fixture
def banco():
    cliente = MongoClient(URL, serverSelectionTimeoutMS=1500)
    try:
        if not cliente.admin.command("hello").get("setName"):
            pytest.skip("O MongoDB de teste não é um replica set.")
    except PyMongoError:
        pytest.skip("MongoDB de teste fora do ar. Rode: docker compose up -d --wait mongo")
    nome = f"teste_{uuid4().hex[:8]}"
    yield cliente[nome]
    cliente.drop_database(nome)
    cliente.close()


def gravar(nome, cadastros):
    async def executar():
        async with AsyncMongoClient(URL) as cliente:
            return await RepositorioCadastrosMongo(cliente, nome).incluir_novos(cadastros)

    return asyncio.run(executar())


def test_importar_duas_vezes_nao_duplica_nem_desfaz_edicao(banco):
    cadastros = simular(registro(ano=2025), registro()).cadastros
    assert gravar(banco.name, cadastros)["criancas"] == 1
    banco.criancas.update_one({}, {"$set": {"nome": "Nome corrigido"}})

    assert set(gravar(banco.name, cadastros).values()) == {0}
    assert banco.criancas.find_one()["nome"] == "Nome corrigido"
    assert banco.inscricoes.count_documents({}) == 2


def test_falha_no_meio_nao_deixa_nada_gravado(banco):
    cadastros = simular(registro()).cadastros
    cadastros.inscricoes.append(
        cadastros.inscricoes[0].__class__(**(cadastros.inscricoes[0].__dict__ | {"id": "outra"}))
    )
    with pytest.raises(PyMongoError):
        gravar(banco.name, cadastros)
    assert banco.criancas.count_documents({}) == 0
