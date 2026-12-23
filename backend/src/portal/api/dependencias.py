from typing import Annotated

from fastapi import Depends, Request

from portal.aplicacao.base import Usuario
from portal.aplicacao.servicos import Servicos
from portal.dominio.erros import SemPermissao

COOKIE = "sessao"


def servicos(request: Request) -> Servicos:
    return request.app.state.servicos


S = Annotated[Servicos, Depends(servicos)]


async def usuario_da_sessao(request: Request, s: S) -> Usuario:
    return await s.acesso.identificar(request.cookies.get(COOKIE, ""))


async def usuario_atual(usuario: Annotated[Usuario, Depends(usuario_da_sessao)]) -> Usuario:
    if usuario.trocar_senha:
        raise SemPermissao("Troque a senha inicial para continuar.")
    return usuario


# QuemSessao serve só para ver quem entrou, trocar a senha inicial e sair.
QuemSessao = Annotated[Usuario, Depends(usuario_da_sessao)]
Quem = Annotated[Usuario, Depends(usuario_atual)]
