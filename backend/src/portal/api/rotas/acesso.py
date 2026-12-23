from dataclasses import asdict

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from portal.api.dependencias import COOKIE, QuemSessao, S

rota = APIRouter(prefix="/acesso", tags=["Acesso"])


class EntradaResponsavel(BaseModel):
    celular: str = Field(max_length=30)
    cpf: str = Field(max_length=20)


class CadastroResponsavel(EntradaResponsavel):
    nome: str = Field(max_length=120)


class EntradaEquipe(BaseModel):
    celular: str = Field(max_length=30)
    senha: str = Field(max_length=200)


class TrocaSenha(BaseModel):
    atual: str = Field(max_length=200)
    nova: str = Field(max_length=200)


def _rede(request: Request) -> str:
    return request.client.host if request.client else "desconhecida"


def _abrir(request: Request, resposta: Response, token: str) -> None:
    resposta.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="lax",
        secure=request.app.state.cookie_seguro,
        max_age=7 * 24 * 3600,
    )


@rota.post("/responsavel", status_code=204)
async def entrar_responsavel(corpo: EntradaResponsavel, request: Request, resposta: Response, s: S):
    token = await s.acesso.entrar_responsavel(corpo.celular, corpo.cpf, _rede(request))
    _abrir(request, resposta, token)


@rota.post("/cadastro", status_code=204)
async def cadastrar(corpo: CadastroResponsavel, request: Request, resposta: Response, s: S):
    token = await s.acesso.cadastrar_responsavel(
        corpo.nome, corpo.celular, corpo.cpf, _rede(request)
    )
    _abrir(request, resposta, token)


@rota.post("/equipe", status_code=204)
async def entrar_equipe(corpo: EntradaEquipe, request: Request, resposta: Response, s: S):
    token = await s.acesso.entrar_equipe(corpo.celular, corpo.senha, _rede(request))
    _abrir(request, resposta, token)


@rota.get("/eu")
async def eu(quem: QuemSessao) -> dict:
    return asdict(quem)


@rota.post("/senha", status_code=204)
async def trocar_senha(corpo: TrocaSenha, quem: QuemSessao, s: S):
    await s.acesso.trocar_senha(quem, corpo.atual, corpo.nova)


@rota.post("/sair", status_code=204)
async def sair(request: Request, resposta: Response, s: S):
    await s.acesso.sair(request.cookies.get(COOKIE, ""))
    resposta.delete_cookie(COOKIE)
