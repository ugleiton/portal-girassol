from datetime import date

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from portal.api.dependencias import Quem, S
from portal.api.esquemas import CriancaEntrada
from portal.aplicacao.gestao import (
    CriancaVista,
    DadosPeriodo,
    DadosTurma,
    InscricaoVista,
    VinculoVista,
)
from portal.dominio.encaixe import Proposta
from portal.dominio.entidades import Historico, Perfil, Periodo, StatusInscricao, Turma

rota = APIRouter(tags=["Gestão"])


class PeriodoEntrada(BaseModel):
    nome: str = Field(max_length=40)
    inicio: date
    fim: date
    inscricoes_de: date | None = None
    inscricoes_ate: date | None = None
    data_corte_idade: date | None = None
    termo_texto: str = Field("", max_length=20000)
    convite_link: str = Field("", max_length=500)
    convite_mensagem: str = Field("", max_length=1000)

    def dados(self) -> DadosPeriodo:
        return DadosPeriodo(**self.model_dump(include=set(PeriodoEntrada.model_fields)))


class PeriodoNovo(PeriodoEntrada):
    copiar_turmas_de: str | None = None


class TurmaEntrada(BaseModel):
    letra: str = Field(max_length=4)
    faixa: str = Field(max_length=30)
    idade_minima: int
    idade_maxima: int
    vagas: int | None = None
    instrutores_ids: list[str] = []

    def dados(self) -> DadosTurma:
        return DadosTurma(**self.model_dump())


class Movimento(BaseModel):
    turma_id: str | None
    motivo: str = Field("", max_length=300)


class InscricaoGestao(BaseModel):
    crianca_id: str
    periodo_id: str
    camiseta: str | None = None


class ResponsavelEntrada(BaseModel):
    nome: str = Field(max_length=120)
    celular: str = Field(max_length=30)


class MembroNovo(BaseModel):
    nome: str = Field(max_length=120)
    celular: str = Field(max_length=30)
    perfis: list[Perfil]
    senha: str = Field(max_length=200)


class MembroAlterado(BaseModel):
    nome: str = Field(max_length=120)
    celular: str = Field(max_length=30)
    perfis: list[Perfil]
    ativo: bool


class SenhaNova(BaseModel):
    senha: str = Field(max_length=200)


class MembroSaida(BaseModel):
    id: str
    nome: str
    celular: str
    perfis: list[Perfil]
    ativo: bool
    trocar_senha: bool


def _membro(m) -> MembroSaida:
    return MembroSaida.model_validate(m, from_attributes=True)


@rota.get("/periodos")
async def listar_periodos(quem: Quem, s: S) -> list[Periodo]:
    return await s.gestao.listar_periodos(quem)


@rota.post("/periodos", status_code=201)
async def criar_periodo(corpo: PeriodoNovo, quem: Quem, s: S) -> Periodo:
    return await s.gestao.criar_periodo(quem, corpo.dados(), corpo.copiar_turmas_de)


@rota.put("/periodos/{id}")
async def alterar_periodo(id: str, corpo: PeriodoEntrada, quem: Quem, s: S) -> Periodo:
    return await s.gestao.alterar_periodo(quem, id, corpo.dados())


@rota.get("/periodos/{id}/turmas")
async def listar_turmas(id: str, quem: Quem, s: S) -> list[Turma]:
    return await s.gestao.listar_turmas(quem, id)


@rota.post("/periodos/{id}/turmas", status_code=201)
async def criar_turma(id: str, corpo: TurmaEntrada, quem: Quem, s: S) -> Turma:
    return await s.gestao.salvar_turma(quem, corpo.dados(), periodo_id=id)


@rota.put("/turmas/{id}")
async def alterar_turma(id: str, corpo: TurmaEntrada, quem: Quem, s: S) -> Turma:
    return await s.gestao.salvar_turma(quem, corpo.dados(), id=id)


@rota.delete("/turmas/{id}", status_code=204)
async def apagar_turma(id: str, quem: Quem, s: S):
    await s.gestao.apagar_turma(quem, id)


@rota.post("/periodos/{id}/publicacao", status_code=204)
async def publicar(id: str, quem: Quem, s: S):
    await s.gestao.publicar_turmas(quem, id)


@rota.delete("/periodos/{id}/publicacao", status_code=204)
async def despublicar(id: str, quem: Quem, s: S):
    await s.gestao.publicar_turmas(quem, id, publicar=False)


@rota.get("/periodos/{id}/inscricoes")
async def listar_inscricoes(id: str, quem: Quem, s: S) -> list[InscricaoVista]:
    return await s.gestao.listar_inscricoes(quem, id)


@rota.get("/periodos/{id}/camisetas")
async def camisetas(id: str, quem: Quem, s: S) -> list[dict]:
    return await s.gestao.camisetas(quem, id)


@rota.post("/periodos/{id}/encaixe/simular")
async def simular_encaixe(id: str, quem: Quem, s: S) -> list[Proposta]:
    return await s.gestao.encaixar(quem, id, gravar=False)


@rota.post("/periodos/{id}/encaixe")
async def encaixar(id: str, quem: Quem, s: S) -> list[Proposta]:
    return await s.gestao.encaixar(quem, id, gravar=True)


@rota.post("/inscricoes", status_code=204)
async def inscrever(corpo: InscricaoGestao, quem: Quem, s: S):
    await s.gestao.inscrever(quem, corpo.crianca_id, corpo.periodo_id, corpo.camiseta)


@rota.patch("/inscricoes/{id}/turma", status_code=204)
async def mover(id: str, corpo: Movimento, quem: Quem, s: S):
    await s.gestao.mover(quem, id, corpo.turma_id, corpo.motivo)


@rota.patch("/inscricoes/{id}/status/{status}", status_code=204)
async def mudar_status(id: str, status: StatusInscricao, quem: Quem, s: S):
    await s.gestao.mudar_status(quem, id, status)


@rota.get("/criancas")
async def listar_criancas(
    quem: Quem, s: S, busca: str = "", conferir: bool = False
) -> list[CriancaVista]:
    return await s.gestao.listar_criancas(quem, busca, conferir)


@rota.put("/criancas/{id}", status_code=204)
async def alterar_crianca(id: str, corpo: CriancaEntrada, quem: Quem, s: S):
    await s.gestao.alterar_crianca(quem, id, corpo.dados())


@rota.delete("/criancas/{id}", status_code=204)
async def arquivar_crianca(id: str, quem: Quem, s: S):
    await s.gestao.arquivar_crianca(quem, id)


@rota.put("/responsaveis/{id}", status_code=204)
async def alterar_responsavel(id: str, corpo: ResponsavelEntrada, quem: Quem, s: S):
    await s.gestao.alterar_responsavel(quem, id, corpo.nome, corpo.celular)


@rota.delete("/responsaveis/{id}/acesso", status_code=204)
async def desfazer_acesso(id: str, quem: Quem, s: S):
    await s.acesso.desfazer_acesso(quem, id)


@rota.get("/vinculos")
async def listar_vinculos(quem: Quem, s: S) -> list[VinculoVista]:
    return await s.gestao.listar_vinculos(quem)


@rota.post("/vinculos/{id}", status_code=204)
async def aceitar_vinculo(id: str, quem: Quem, s: S):
    await s.gestao.decidir_vinculo(quem, id, aceitar=True)


@rota.delete("/vinculos/{id}", status_code=204)
async def recusar_vinculo(id: str, quem: Quem, s: S):
    await s.gestao.decidir_vinculo(quem, id, aceitar=False)


@rota.get("/equipe")
async def listar_equipe(quem: Quem, s: S) -> list[MembroSaida]:
    return [_membro(m) for m in await s.acesso.listar_equipe(quem)]


@rota.post("/equipe", status_code=201)
async def criar_membro(corpo: MembroNovo, quem: Quem, s: S) -> MembroSaida:
    return _membro(await s.acesso.criar_membro(quem, **corpo.model_dump()))


@rota.put("/equipe/{id}")
async def alterar_membro(id: str, corpo: MembroAlterado, quem: Quem, s: S) -> MembroSaida:
    return _membro(await s.acesso.alterar_membro(quem, id, **corpo.model_dump()))


@rota.put("/equipe/{id}/senha", status_code=204)
async def redefinir_senha(id: str, corpo: SenhaNova, quem: Quem, s: S):
    await s.acesso.redefinir_senha(quem, id, corpo.senha)


@rota.get("/historico")
async def historico(quem: Quem, s: S, alvo_id: str | None = None) -> list[Historico]:
    return await s.gestao.ver_historico(quem, alvo_id)


@rota.get("/qrcode.svg")
async def qrcode(request: Request, quem: Quem, s: S) -> Response:
    """QR code do link de inscrição, para cartaz ou projeção."""
    s.gestao.exigir_gestor(quem)
    return Response(request.app.state.gerar_qrcode(), media_type="image/svg+xml")
