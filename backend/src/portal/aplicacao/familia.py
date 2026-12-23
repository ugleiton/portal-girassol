"""O que o responsável faz: conferir os filhos e renovar a inscrição."""

from dataclasses import dataclass, replace
from datetime import date

from portal.aplicacao.acesso import ler_celular
from portal.aplicacao.base import CasosDeUso, Usuario, achado, novo_uuid
from portal.dominio.encaixe import idade_em, turmas_para
from portal.dominio.entidades import (
    Crianca,
    Inscricao,
    PedidoVinculo,
    Periodo,
    StatusInscricao,
)
from portal.dominio.erros import Conflito, NaoEncontrado, RegraViolada
from portal.dominio.identidade import Identificacao, semelhanca
from portal.dominio.valores import CAMISETAS, limpar_nome


@dataclass
class DadosCrianca:
    nome: str
    nascimento: date
    restricoes: str = ""
    observacoes: str = ""


@dataclass
class FilhoVista:
    id: str
    nome: str
    nascimento: date | None
    idade: int | None
    restricoes: str
    observacoes: str
    situacao: str | None  # None: ainda não renovou
    turma: str | None
    camiseta: str | None


@dataclass
class ConviteVista:
    periodo_id: str
    periodo: str
    link: str
    mensagem: str


@dataclass
class FamiliaVista:
    nome: str
    celular: str | None
    periodo: Periodo | None
    filhos: list[FilhoVista]
    aguardando_vinculo: list[str]
    convites: list[ConviteVista]


def validar_crianca(dados: DadosCrianca, hoje: date) -> DadosCrianca:
    dados.nome = limpar_nome(dados.nome)
    if len(dados.nome.split()) < 2:
        raise RegraViolada("Informe nome e sobrenome da criança.")
    if dados.nascimento > hoje or idade_em(dados.nascimento, hoje) > 17:
        raise RegraViolada("Confira a data de nascimento da criança.")
    dados.restricoes, dados.observacoes = dados.restricoes.strip(), dados.observacoes.strip()
    return dados


class Familia(CasosDeUso):
    async def ver(self, quem: Usuario) -> FamiliaVista:
        self.exigir_responsavel(quem)
        eu = achado(await self.dados.responsaveis.obter(quem.id), "Responsável")
        periodo = await self._periodo_aberto()
        filhos = await self.dados.criancas.listar(responsaveis_ids=quem.id, ativa=True)
        inscricoes = await self.dados.inscricoes.listar(crianca_id={c.id for c in filhos})
        turmas = {t.id: t for t in await self.dados.turmas.listar()}
        vistas = []
        for c in sorted(filhos, key=lambda c: c.nome):
            suas = [i for i in inscricoes if i.crianca_id == c.id]
            atual = next((i for i in suas if periodo and i.periodo_id == periodo.id), None)
            if atual and atual.status == StatusInscricao.CANCELADA:
                atual = None
            turma = turmas.get(atual.turma_id) if atual and atual.turma_id else None
            publicada = turma is not None and turma.publicada
            situacao = atual.status.value if atual else None
            if situacao == StatusInscricao.ENCAIXADA and not publicada:
                situacao = StatusInscricao.ENVIADA.value
            anterior = max(
                (i for i in suas if i.camiseta and i.enviada_em),
                key=lambda i: i.enviada_em,
                default=None,
            )
            vistas.append(
                FilhoVista(
                    c.id,
                    c.nome,
                    c.nascimento,
                    idade_em(c.nascimento, self.hoje) if c.nascimento else None,
                    c.restricoes,
                    c.observacoes,
                    situacao,
                    turma.nome if turma and publicada else None,
                    (
                        atual or anterior or Inscricao("", "", "", None, StatusInscricao.ENVIADA)
                    ).camiseta,
                )
            )
        pedidos = await self.dados.vinculos.listar(responsavel_id=quem.id)
        return FamiliaVista(
            eu.nome,
            eu.celular,
            # O convite costuma ser de um grupo privado: só vai em `convites`.
            replace(periodo, convite_link="", convite_mensagem="") if periodo else None,
            vistas,
            [p.nome_informado for p in pedidos],
            await self._convites(inscricoes),
        )

    async def _convites(self, inscricoes: list[Inscricao]) -> list[ConviteVista]:
        inscritos = {i.periodo_id for i in inscricoes if i.status != StatusInscricao.CANCELADA}
        periodos = await self.dados.periodos.listar(id=inscritos)
        return [
            ConviteVista(p.id, p.nome, p.convite_link, p.convite_mensagem)
            for p in sorted(periodos, key=lambda p: p.inicio)
            if p.convite_link and p.fim >= self.hoje
        ]

    async def alterar_dados(self, quem: Usuario, nome: str, celular: str) -> None:
        self.exigir_responsavel(quem)
        eu = achado(await self.dados.responsaveis.obter(quem.id), "Responsável")
        nome = limpar_nome(nome)
        if len(nome.split()) < 2:
            raise RegraViolada("Informe nome e sobrenome.")
        eu.nome, eu.celular = nome, ler_celular(celular)
        eu.outros_celulares = [n for n in eu.outros_celulares if n != eu.celular]
        await self.dados.responsaveis.salvar(eu)
        await self.registrar(quem, "dados do responsável alterados", eu.id)

    async def incluir_filho(self, quem: Usuario, dados: DadosCrianca) -> str | None:
        """Devolve o id, ou None se a criança já existe e a gestão precisa vincular."""
        self.exigir_responsavel(quem)
        dados = validar_crianca(dados, self.hoje)
        nova = Identificacao(dados.nome, dados.nascimento)
        for outra in await self.dados.criancas.listar(nascimento=dados.nascimento, ativa=True):
            if not semelhanca(nova, Identificacao(outra.nome, outra.nascimento)):
                continue
            if quem.id in outra.responsaveis_ids:
                raise Conflito(f"{outra.nome} já está na sua lista.")
            pedidos = await self.dados.vinculos.listar(responsavel_id=quem.id, crianca_id=outra.id)
            if not pedidos:
                await self.dados.vinculos.salvar(
                    PedidoVinculo(novo_uuid(), quem.id, outra.id, dados.nome, self.relogio.agora())
                )
            return None
        crianca = Crianca(
            novo_uuid(),
            dados.nome,
            dados.nascimento,
            [quem.id],
            dados.restricoes,
            dados.observacoes,
        )
        await self.dados.criancas.salvar(crianca)
        await self.registrar(quem, "criança incluída", crianca.id)
        return crianca.id

    async def alterar_filho(self, quem: Usuario, id: str, dados: DadosCrianca) -> None:
        crianca = await self._meu_filho(quem, id)
        dados = validar_crianca(dados, self.hoje)
        crianca.nome, crianca.nascimento = dados.nome, dados.nascimento
        crianca.restricoes, crianca.observacoes = dados.restricoes, dados.observacoes
        crianca.conferir = []  # a família acabou de conferir
        await self.dados.criancas.salvar(crianca)
        await self.registrar(quem, "ficha alterada", crianca.id)

    async def renovar(
        self, quem: Usuario, periodo_id: str, camisetas: dict[str, str | None], aceite: bool
    ) -> None:
        """Inscreve um ou mais filhos. Reenviar só atualiza a camiseta."""
        self.exigir_responsavel(quem)
        periodo = achado(await self.dados.periodos.obter(periodo_id), "Período")
        if not periodo.aberto_em(self.hoje):
            raise RegraViolada("As inscrições desse período não estão abertas.")
        if not aceite:
            raise RegraViolada("É preciso aceitar o comunicado para enviar a inscrição.")
        if not camisetas:
            raise RegraViolada("Escolha ao menos uma criança.")
        filhos = [await self._meu_filho(quem, id) for id in camisetas]
        for filho in filhos:
            if filho.nascimento is None:
                raise RegraViolada(f"Informe a data de nascimento de {filho.nome}.")
            if camisetas[filho.id] and camisetas[filho.id] not in CAMISETAS:
                raise RegraViolada("Escolha um tamanho de camiseta da lista.")
        turmas = await self.dados.turmas.listar(periodo_id=periodo.id)
        for filho in filhos:
            inscricao = next(
                iter(
                    await self.dados.inscricoes.listar(crianca_id=filho.id, periodo_id=periodo.id)
                ),
                None,
            )
            if inscricao is None:
                inscricao = Inscricao(
                    novo_uuid(), filho.id, periodo.id, quem.id, StatusInscricao.ENVIADA
                )
            elif inscricao.status == StatusInscricao.CANCELADA:
                inscricao.status = StatusInscricao.ENVIADA
            sugeridas = turmas_para(filho.nascimento, periodo.data_corte_idade, turmas)
            inscricao.turma_sugerida_id = sugeridas[0].id if sugeridas else None
            inscricao.camiseta = camisetas[filho.id]
            inscricao.enviada_em = self.relogio.agora()
            inscricao.termo_aceito, inscricao.termo_versao = True, periodo.termo_versao
            await self.dados.inscricoes.salvar(inscricao)
            await self.registrar(quem, "inscrição enviada", inscricao.id, periodo.nome)

    async def _periodo_aberto(self) -> Periodo | None:
        abertos = [p for p in await self.dados.periodos.listar() if p.aberto_em(self.hoje)]
        return min(abertos, key=lambda p: p.inicio, default=None)

    async def _meu_filho(self, quem: Usuario, id: str) -> Crianca:
        self.exigir_responsavel(quem)
        crianca = await self.dados.criancas.obter(id)
        # A mesma resposta para "não existe" e "não é seu".
        if crianca is None or quem.id not in crianca.responsaveis_ids or not crianca.ativa:
            raise NaoEncontrado("Criança: não encontramos esse registro.")
        return crianca
