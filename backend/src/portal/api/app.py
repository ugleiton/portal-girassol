"""Monta a API a partir dos casos de uso já ligados."""

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from portal.api.rotas import acesso, familia, gestao, planejamento, sala, saude
from portal.dominio import erros

CODIGOS = {
    erros.RegraViolada: 422,
    erros.NaoEncontrado: 404,
    erros.SemPermissao: 403,
    erros.Conflito: 409,
    erros.CredencialInvalida: 401,
    erros.MuitasTentativas: 429,
}


def criar_app(
    ciclo_de_vida: Callable[[FastAPI], AbstractAsyncContextManager[None] | AsyncIterator[None]],
) -> FastAPI:
    app = FastAPI(
        title="Portal Girassol",
        lifespan=ciclo_de_vida,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )

    @app.exception_handler(erros.ErroPortal)
    async def erro_portal(_: Request, erro: erros.ErroPortal) -> JSONResponse:
        return JSONResponse({"mensagem": str(erro)}, CODIGOS.get(type(erro), 400))

    @app.exception_handler(RequestValidationError)
    async def erro_validacao(_: Request, erro: RequestValidationError) -> JSONResponse:
        # Só os nomes dos campos: o conteúdo pode ter CPF ou senha.
        campos = sorted({str(e["loc"][-1]) for e in erro.errors()})
        return JSONResponse({"mensagem": f"Confira o preenchimento: {', '.join(campos)}."}, 422)

    @app.middleware("http")
    async def sem_cache(request: Request, seguir):
        resposta = await seguir(request)
        resposta.headers["Cache-Control"] = "no-store"
        return resposta

    for modulo in (saude, acesso, familia, gestao, sala, planejamento):
        app.include_router(modulo.rota, prefix="/api")
    return app
