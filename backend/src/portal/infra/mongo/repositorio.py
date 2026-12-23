"""Repositório genérico: uma coleção por entidade."""

from dataclasses import asdict
from datetime import UTC, date, datetime, time

from pydantic import TypeAdapter
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from portal.aplicacao.portas import Dados
from portal.dominio import entidades as e
from portal.dominio.erros import Conflito

REPETIDO = {
    "responsaveis": "Esse celular já está em outro cadastro.",
    "equipe": "Esse celular já está em outro cadastro da equipe.",
    "periodos": "Já existe um período com esse nome.",
    "turmas": "Já existe uma turma com essa letra no período.",
    "temas": "Já existe um tema com esse título.",
}


def _valor(valor: object) -> object:
    if isinstance(valor, dict):
        return {k: _valor(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_valor(v) for v in valor]
    # O MongoDB não guarda data sem hora, nem hora sem data.
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return datetime.combine(valor, time(), UTC)
    if isinstance(valor, time):
        return valor.isoformat()
    return valor


def para_documento(entidade) -> dict:
    documento = _valor(asdict(entidade))
    documento["_id"] = documento.pop("id")
    return documento


def _filtro(filtro: dict) -> dict:
    return {
        "_id" if campo == "id" else campo: (
            {"$in": [_valor(v) for v in valor]} if isinstance(valor, set) else _valor(valor)
        )
        for campo, valor in filtro.items()
    }


class RepositorioMongo[T]:
    def __init__(self, banco: AsyncDatabase, colecao: str, tipo: type[T]) -> None:
        self._colecao = banco[colecao]
        self._nome = colecao
        self._leitor = TypeAdapter(tipo)

    def _entidade(self, documento: dict) -> T:
        documento["id"] = documento.pop("_id")
        return self._leitor.validate_python(documento)

    async def obter(self, id: str) -> T | None:
        documento = await self._colecao.find_one({"_id": id})
        return self._entidade(documento) if documento else None

    async def listar(self, **filtro: object) -> list[T]:
        return [self._entidade(d) async for d in self._colecao.find(_filtro(filtro))]

    async def salvar(self, entidade: T) -> None:
        documento = para_documento(entidade)
        id = documento.pop("_id")
        try:
            await self._colecao.update_one(
                {"_id": id},
                {"$set": documento, "$setOnInsert": {"criado_em": datetime.now(UTC)}}
                if "criado_em" not in documento
                else {"$set": documento},
                upsert=True,
            )
        except DuplicateKeyError as erro:
            raise Conflito(REPETIDO.get(self._nome, "Esse registro já existe.")) from erro

    async def salvar_se(self, entidade: T, **condicao: object) -> bool:
        documento = para_documento(entidade)
        id = documento.pop("_id")
        r = await self._colecao.update_one({"_id": id} | _filtro(condicao), {"$set": documento})
        return r.matched_count == 1

    async def apagar(self, **filtro: object) -> None:
        if not filtro:
            raise ValueError("Informe o que apagar.")
        await self._colecao.delete_many(_filtro(filtro))


def montar_dados(cliente: AsyncMongoClient, nome: str) -> Dados:
    banco = cliente.get_database(
        nome, codec_options=cliente.codec_options.with_options(tz_aware=True)
    )
    tipos = {
        "responsaveis": e.Responsavel,
        "criancas": e.Crianca,
        "periodos": e.Periodo,
        "turmas": e.Turma,
        "inscricoes": e.Inscricao,
        "equipe": e.Membro,
        "vinculos": e.PedidoVinculo,
        "temas": e.Tema,
        "cronogramas": e.Cronograma,
        "chamadas": e.Chamada,
        "planos": e.PlanoAula,
        "sessoes": e.Sessao,
        "historico": e.Historico,
    }
    return Dados(**{n: RepositorioMongo(banco, n, tipo) for n, tipo in tipos.items()})


async def criar_indices(banco: AsyncDatabase) -> None:
    unicos = {
        "periodos": ["nome"],
        "turmas": ["periodo_id", "letra"],
        "inscricoes": ["crianca_id", "periodo_id"],
        "equipe": ["celular"],
        "vinculos": ["responsavel_id", "crianca_id"],
        "temas": ["titulo"],
        "cronogramas": ["turma_id"],
        "chamadas": ["encontro_id"],
    }
    for colecao, campos in unicos.items():
        await banco[colecao].create_index([(c, ASCENDING) for c in campos], unique=True)
    await banco.responsaveis.create_index(
        "celular", unique=True, partialFilterExpression={"celular": {"$type": "string"}}
    )
    buscas = {
        "responsaveis": ["outros_celulares"],
        "criancas": ["responsaveis_ids", "nascimento"],
        "turmas": ["instrutores_ids"],
        "inscricoes": ["turma_id", "periodo_id"],
        "chamadas": ["turma_id"],
        "planos": ["tema_id", "autor_id", "encontro_id"],
        "sessoes": ["usuario_id"],
        "historico": ["alvo_id"],
    }
    for colecao, campos in buscas.items():
        for campo in campos:
            await banco[colecao].create_index(campo)
    await banco.sessoes.create_index("expira_em", expireAfterSeconds=0)
    await banco.tentativas.create_index("expira_em", expireAfterSeconds=0)
