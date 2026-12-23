"""Liga a API à infraestrutura."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pymongo import AsyncMongoClient

from portal.api.rotas import saude
from portal.infra.config import Config


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    config = Config()
    async with AsyncMongoClient(config.mongo_url, serverSelectionTimeoutMS=3000) as cliente:
        app.state.mongo = cliente
        yield


app = FastAPI(title="Portal Girassol", lifespan=ciclo_de_vida)
app.include_router(saude.rota)
