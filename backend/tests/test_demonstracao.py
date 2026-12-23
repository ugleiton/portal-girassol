import asyncio
from datetime import date

from pymongo import AsyncMongoClient

from portal.demonstracao import cpf_ficticio, preencher
from portal.dominio.valores import ler_cpf
from portal.infra.config import Config
from portal.infra.mongo.repositorio import criar_indices
from portal.infra.seguranca import RelogioLocal
from portal.montagem import montar
from tests.conftest import URL


def test_cpf_ficticio_passa_na_validacao():
    assert ler_cpf(cpf_ficticio(7))


def test_demonstracao_preenche_o_portal(banco):
    async def executar():
        config = Config(mongo_banco=banco.name, chave_secreta="x" * 32)
        async with AsyncMongoClient(URL) as cliente:
            await criar_indices(cliente[banco.name])
            await preencher(montar(cliente, config), RelogioLocal().agora().date())

    asyncio.run(executar())
    assert banco.criancas.count_documents({}) == 15
    assert banco.chamadas.count_documents({}) == 4
    assert banco.planos.count_documents({"status": "pronto"}) == 1
    assert "10000000" not in str(list(banco.responsaveis.find()))
    assert date.today().year == int(banco.periodos.find_one({"inscricoes_de": None})["nome"])
