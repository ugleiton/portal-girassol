from fastapi import APIRouter, HTTPException, Request
from pymongo.errors import PyMongoError

rota = APIRouter(tags=["Saúde"])


@rota.get("/saude")
async def saude(request: Request) -> dict[str, str]:
    try:
        await request.app.state.mongo.admin.command("ping")
    except PyMongoError as erro:
        raise HTTPException(503, "Banco de dados indisponível.") from erro
    return {"situacao": "ok"}
