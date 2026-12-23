from datetime import date, time
from typing import Annotated

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, Field

from portal.api.dependencias import Quem, S
from portal.aplicacao.planejamento import (
    CronogramaVista,
    DadosEncontro,
    DadosPlano,
    DadosTema,
    PlanoVista,
)
from portal.dominio.entidades import Momento, StatusPlano, Tema, TipoEncontro

rota = APIRouter(tags=["Planejamento"])


class TemaEntrada(BaseModel):
    titulo: str = Field(max_length=120)
    descricao: str = Field("", max_length=5000)
    idade_sugerida: str = Field("", max_length=60)
    links: list[str] = Field([], max_length=20)
    arquivado: bool = False


class EncontroEntrada(BaseModel):
    id: str | None = None
    data: date
    inicio: time
    fim: time
    tipo: TipoEncontro
    tema_id: str
    cancelado: bool = False


class CronogramaEntrada(BaseModel):
    encontros: list[EncontroEntrada] = Field(max_length=400)
    publicado: bool


class Copia(BaseModel):
    origem_turma_id: str


class PlanoNovo(BaseModel):
    turma_id: str
    encontro_id: str
    copiar_de: str | None = None


class MomentoEntrada(BaseModel):
    titulo: str = Field(max_length=120)
    minutos: int = Field(ge=1, le=600)
    descricao: str = Field("", max_length=5000)


class PlanoEntrada(BaseModel):
    objetivo: str = Field("", max_length=5000)
    momentos: list[MomentoEntrada] = Field([], max_length=40)
    materiais: list[str] = Field([], max_length=60)
    observacoes: str = Field("", max_length=5000)
    status: StatusPlano = StatusPlano.RASCUNHO


def _pdf(conteudo: bytes, nome: str) -> Response:
    return Response(
        conteudo,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nome}.pdf"'},
    )


@rota.get("/temas")
async def listar_temas(quem: Quem, s: S, arquivados: bool = False) -> list[Tema]:
    return await s.planejamento.listar_temas(quem, arquivados)


@rota.post("/temas", status_code=201)
async def criar_tema(corpo: TemaEntrada, quem: Quem, s: S) -> Tema:
    return await s.planejamento.salvar_tema(quem, DadosTema(**corpo.model_dump()))


@rota.put("/temas/{id}")
async def alterar_tema(id: str, corpo: TemaEntrada, quem: Quem, s: S) -> Tema:
    return await s.planejamento.salvar_tema(quem, DadosTema(**corpo.model_dump()), id)


@rota.get("/periodos/{id}/cronogramas")
async def cronogramas_do_periodo(id: str, quem: Quem, s: S) -> list[CronogramaVista]:
    return await s.planejamento.cronogramas_do_periodo(quem, id)


@rota.get("/turmas/{id}/cronograma")
async def ver_cronograma(id: str, quem: Quem, s: S) -> CronogramaVista:
    return await s.planejamento.ver_cronograma(quem, id)


@rota.put("/turmas/{id}/cronograma", status_code=204)
async def salvar_cronograma(id: str, corpo: CronogramaEntrada, quem: Quem, s: S):
    encontros = [DadosEncontro(**e.model_dump()) for e in corpo.encontros]
    await s.planejamento.salvar_cronograma(quem, id, encontros, corpo.publicado)


@rota.post("/turmas/{id}/cronograma/copia")
async def copiar_cronograma(id: str, corpo: Copia, quem: Quem, s: S) -> dict:
    fora = await s.planejamento.copiar_cronograma(quem, corpo.origem_turma_id, id)
    return {"fora_do_periodo": fora}


@rota.get("/turmas/{id}/cronograma/pdf")
async def cronograma_pdf(
    id: str,
    quem: Quem,
    s: S,
    mes: Annotated[list[int] | None, Query()] = None,
    economico: bool = False,
) -> Response:
    return _pdf(
        await s.impressos.cronograma(quem, id, set(mes) if mes else None, economico), "cronograma"
    )


@rota.get("/turmas/{id}/lista/pdf")
async def lista_pdf(
    id: str,
    quem: Quem,
    s: S,
    completa: bool = False,
    encontro_id: str | None = None,
    economico: bool = False,
) -> Response:
    return _pdf(await s.impressos.lista(quem, id, completa, encontro_id, economico), "lista")


@rota.get("/planos")
async def listar_planos(
    quem: Quem,
    s: S,
    tema_id: str | None = None,
    meus: bool = False,
    turma_id: str | None = None,
) -> list[PlanoVista]:
    return await s.planejamento.listar_planos(quem, tema_id, meus, turma_id)


@rota.post("/planos", status_code=201)
async def criar_plano(corpo: PlanoNovo, quem: Quem, s: S) -> dict:
    plano = await s.planejamento.criar_plano(
        quem, corpo.turma_id, corpo.encontro_id, corpo.copiar_de
    )
    return {"id": plano.id}


@rota.get("/planos/{id}")
async def ver_plano(id: str, quem: Quem, s: S) -> PlanoVista:
    return await s.planejamento.ver_plano(quem, id)


@rota.put("/planos/{id}", status_code=204)
async def salvar_plano(id: str, corpo: PlanoEntrada, quem: Quem, s: S):
    dados = DadosPlano(
        corpo.objetivo,
        [Momento(**m.model_dump()) for m in corpo.momentos],
        corpo.materiais,
        corpo.observacoes,
        corpo.status,
    )
    await s.planejamento.salvar_plano(quem, id, dados)


@rota.delete("/planos/{id}", status_code=204)
async def apagar_plano(id: str, quem: Quem, s: S):
    await s.planejamento.apagar_plano(quem, id)


@rota.get("/planos/{id}/pdf")
async def plano_pdf(id: str, quem: Quem, s: S, economico: bool = False) -> Response:
    return _pdf(await s.impressos.plano(quem, id, economico), "plano-de-aula")
