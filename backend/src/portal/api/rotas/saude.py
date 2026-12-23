from fastapi import APIRouter, HTTPException, Request

rota = APIRouter(tags=["Saúde"])


@rota.get("/saude")
async def saude(request: Request) -> dict[str, str]:
    try:
        await request.app.state.mongo.admin.command("ping")
    except Exception as erro:
        raise HTTPException(503, "Banco de dados indisponível.") from erro
    return {"situacao": "ok"}
