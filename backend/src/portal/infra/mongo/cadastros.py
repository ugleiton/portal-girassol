"""Gravação dos cadastros no MongoDB."""

from dataclasses import asdict
from datetime import UTC, date, datetime, time

from pymongo import ASCENDING, AsyncMongoClient, UpdateOne

from portal.aplicacao.portas import Cadastros

COLECOES = ("responsaveis", "criancas", "periodos", "turmas", "inscricoes")


def para_documento(entidade) -> dict:
    documento = {k: _valor(v) for k, v in asdict(entidade).items()}
    documento["_id"] = documento.pop("id")
    return documento


def _valor(valor):
    # O MongoDB não guarda data sem hora.
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return datetime.combine(valor, time(), UTC)
    return valor


class RepositorioCadastrosMongo:
    def __init__(self, cliente: AsyncMongoClient, banco: str) -> None:
        self._cliente = cliente
        self._banco = cliente[banco]

    async def criar_indices(self) -> None:
        await self._banco.responsaveis.create_index(
            "celular", unique=True, partialFilterExpression={"celular": {"$type": "string"}}
        )
        await self._banco.criancas.create_index("responsaveis_ids")
        await self._banco.periodos.create_index("nome", unique=True)
        await self._banco.turmas.create_index(
            [("periodo_id", ASCENDING), ("letra", ASCENDING)], unique=True
        )
        await self._banco.inscricoes.create_index(
            [("crianca_id", ASCENDING), ("periodo_id", ASCENDING)], unique=True
        )
        await self._banco.inscricoes.create_index("turma_id")

    async def incluir_novos(self, cadastros: Cadastros) -> dict[str, int]:
        await self.criar_indices()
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
