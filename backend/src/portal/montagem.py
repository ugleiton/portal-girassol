"""Liga os casos de uso à infraestrutura."""

from pymongo import AsyncMongoClient

from portal.aplicacao.servicos import Servicos, montar_servicos
from portal.infra.config import Config
from portal.infra.mongo.repositorio import montar_dados
from portal.infra.pdf.gerador import GeradorPdfWeasy
from portal.infra.seguranca import CifradorArgon2, LimiteTentativasMongo, RelogioLocal


def montar(cliente: AsyncMongoClient, config: Config) -> Servicos:
    return montar_servicos(
        dados=montar_dados(cliente, config.mongo_banco),
        relogio=RelogioLocal(),
        cifrador=CifradorArgon2(config.chave_secreta),
        limite=LimiteTentativasMongo(cliente[config.mongo_banco]),
        pdf=GeradorPdfWeasy(),
    )
