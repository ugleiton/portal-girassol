from fastapi import APIRouter
from pydantic import BaseModel

from portal.api.dependencias import Quem, S
from portal.aplicacao.sala import AlunoVista, ChamadaVista, FrequenciaVista, TurmaVista
from portal.dominio.entidades import Situacao

rota = APIRouter(tags=["Sala"])


class ChamadaEntrada(BaseModel):
    presencas: dict[str, Situacao]


@rota.get("/minhas-turmas")
async def minhas_turmas(quem: Quem, s: S) -> list[TurmaVista]:
    return await s.sala.minhas_turmas(quem)


@rota.get("/turmas/{id}/criancas")
async def alunos(id: str, quem: Quem, s: S) -> list[AlunoVista]:
    return await s.sala.alunos(quem, id)


@rota.get("/turmas/{id}/frequencia")
async def frequencia(id: str, quem: Quem, s: S) -> list[FrequenciaVista]:
    return await s.sala.frequencia(quem, id)


@rota.get("/turmas/{id}/encontros/{encontro_id}/chamada")
async def ver_chamada(id: str, encontro_id: str, quem: Quem, s: S) -> ChamadaVista:
    return await s.sala.ver_chamada(quem, id, encontro_id)


@rota.put("/turmas/{id}/encontros/{encontro_id}/chamada", status_code=204)
async def salvar_chamada(id: str, encontro_id: str, corpo: ChamadaEntrada, quem: Quem, s: S):
    await s.sala.salvar_chamada(quem, id, encontro_id, corpo.presencas)
