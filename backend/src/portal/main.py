"""Liga a API à infraestrutura."""

import io
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import segno
from fastapi import FastAPI
from pymongo import AsyncMongoClient

from portal.api.app import criar_app
from portal.infra.config import Config
from portal.infra.mongo.repositorio import criar_indices
from portal.montagem import montar


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    config = Config()

    def gerar_qrcode() -> bytes:
        saida = io.BytesIO()
        qr = segno.make(config.url_publica, error="h")
        qr.save(saida, kind="svg", scale=10, dark="#43290f")
        return saida.getvalue()

    async with AsyncMongoClient(config.mongo_url, serverSelectionTimeoutMS=5000) as cliente:
        await criar_indices(cliente[config.mongo_banco])
        app.state.mongo = cliente
        app.state.cookie_seguro = config.cookie_seguro
        app.state.gerar_qrcode = gerar_qrcode
        app.state.servicos = montar(cliente, config)
        yield


app = criar_app(ciclo_de_vida)
