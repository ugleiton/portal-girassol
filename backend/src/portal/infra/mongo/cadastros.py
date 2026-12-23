"""Gravação dos cadastros no MongoDB."""

from datetime import UTC, datetime

from pymongo import AsyncMongoClient, UpdateOne

from portal.aplicacao.portas import Cadastros
from portal.infra.mongo.repositorio import criar_indices, para_documento

COLECOES = ("responsaveis", "criancas", "periodos", "turmas", "inscricoes")


class RepositorioCadastrosMongo:
    def __init__(self, cliente: AsyncMongoClient, banco: str) -> None:
        self._cliente = cliente
        self._banco = cliente[banco]

    async def incluir_novos(self, cadastros: Cadastros) -> dict[str, int]:
        await criar_indices(self._banco)
        agora = datetime.now(UTC)
        incluidos = {}
        async with self._cliente.start_session() as sessao:
            async with await sessao.start_transaction():
                for nome in COLECOES:
                    operacoes = []
                    for entidade in getattr(cadastros, nome):
                        documento = para_documento(entidade) | {"criado_em": agora}
                        operacoes.append(
                            UpdateOne(
                                {"_id": documento.pop("_id")},
                                {"$setOnInsert": documento},
                                upsert=True,
                            )
                        )
                    incluidos[nome] = 0
                    if operacoes:
                        r = await self._banco[nome].bulk_write(operacoes, session=sessao)
                        incluidos[nome] = r.upserted_count
        return incluidos
