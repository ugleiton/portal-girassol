"""Cria o primeiro gestor do portal."""

import argparse
import asyncio
import getpass

from pymongo import AsyncMongoClient

from portal.dominio.entidades import Perfil
from portal.dominio.erros import ErroPortal
from portal.infra.config import Config
from portal.infra.mongo.repositorio import criar_indices
from portal.montagem import montar


async def criar(nome: str, celular: str, senha: str) -> None:
    config = Config()
    async with AsyncMongoClient(config.mongo_url, serverSelectionTimeoutMS=5000) as cliente:
        await criar_indices(cliente[config.mongo_banco])
        servicos = montar(cliente, config)
        await servicos.acesso.criar_membro(None, nome, celular, [Perfil.GESTOR], senha)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nome")
    parser.add_argument("celular", help="com DDD")
    args = parser.parse_args()
    senha = getpass.getpass("Senha inicial (será trocada no primeiro acesso): ")
    try:
        asyncio.run(criar(args.nome, args.celular, senha))
    except ErroPortal as erro:
        parser.error(str(erro))
    print("Gestor criado.")


if __name__ == "__main__":
    main()
