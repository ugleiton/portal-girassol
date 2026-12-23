import asyncio

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

from portal.infra.mongo.cadastros import RepositorioCadastrosMongo
from tests.conftest import URL
from tests.test_importacao import registro, simular


@pytest.fixture(autouse=True)
def replica_set(banco):
    if not banco.client.admin.command("hello").get("setName"):
        pytest.skip("Transações precisam de um replica set.")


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
