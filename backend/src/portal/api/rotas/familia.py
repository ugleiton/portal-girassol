from fastapi import APIRouter
from pydantic import BaseModel, Field

from portal.api.dependencias import Quem, S
from portal.api.esquemas import CriancaEntrada
from portal.aplicacao.familia import FamiliaVista

rota = APIRouter(prefix="/meus", tags=["Família"])


class MeusDados(BaseModel):
    nome: str = Field(max_length=120)
    celular: str = Field(max_length=30)


class ItemInscricao(BaseModel):
    crianca_id: str
    camiseta: str | None = None


class Renovacao(BaseModel):
    periodo_id: str
    criancas: list[ItemInscricao] = Field(max_length=20)
    aceite: bool


@rota.get("")
async def ver(quem: Quem, s: S) -> FamiliaVista:
    return await s.familia.ver(quem)


@rota.put("/dados", status_code=204)
async def alterar_dados(corpo: MeusDados, quem: Quem, s: S):
    await s.familia.alterar_dados(quem, corpo.nome, corpo.celular)


@rota.post("/filhos", status_code=201)
async def incluir(corpo: CriancaEntrada, quem: Quem, s: S) -> dict:
    id = await s.familia.incluir_filho(quem, corpo.dados())
    return {"id": id, "aguardando_vinculo": id is None}


@rota.put("/filhos/{id}", status_code=204)
async def alterar(id: str, corpo: CriancaEntrada, quem: Quem, s: S):
    await s.familia.alterar_filho(quem, id, corpo.dados())


@rota.post("/inscricoes", status_code=204)
async def renovar(corpo: Renovacao, quem: Quem, s: S):
    camisetas = {c.crianca_id: c.camiseta for c in corpo.criancas}
    await s.familia.renovar(quem, corpo.periodo_id, camisetas, corpo.aceite)
