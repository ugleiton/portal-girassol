"""O que a gestão faz: períodos, turmas, encaixe e cadastros."""

from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date

from portal.aplicacao.acesso import ler_celular
from portal.aplicacao.base import CasosDeUso, Usuario, achado, novo_uuid
from portal.aplicacao.familia import DadosCrianca, validar_crianca
from portal.dominio.encaixe import Proposta, idade_em, propor_encaixe, turmas_para
from portal.dominio.entidades import (
    Crianca,
    Encaixe,
    Historico,
    Inscricao,
    ModoEncaixe,
    PedidoVinculo,
    Periodo,
    Responsavel,
    StatusInscricao,
    Turma,
)
from portal.dominio.erros import Conflito, RegraViolada
from portal.dominio.valores import CAMISETAS, chave_texto, limpar_nome


@dataclass
class DadosPeriodo:
    nome: str
    inicio: date
    fim: date
    inscricoes_de: date | None = None
    inscricoes_ate: date | None = None
    data_corte_idade: date | None = None
    termo_texto: str = ""
    convite_link: str = ""
    convite_mensagem: str = ""


@dataclass
class DadosTurma:
    letra: str
    faixa: str
    idade_minima: int
    idade_maxima: int
    vagas: int | None = None
    instrutores_ids: list[str] = field(default_factory=list)


@dataclass
class InscricaoVista:
    id: str
    crianca_id: str
    crianca: str
    nascimento: date | None
    idade: int | None  # na data de corte
    responsavel: str
    celular: str | None
    status: StatusInscricao
    turma_id: str | None
    turma_sugerida_id: str | None
    camiseta: str | None
    fora_da_faixa: bool
    encaixe: Encaixe | None
    conferir: list[str]


@dataclass
class ResponsavelVista:
    id: str
    nome: str
    celular: str | None
    outros_celulares: list[str]
    acesso: str
    cpf_final: str | None
    conferir: list[str]


@dataclass
class CriancaVista:
    crianca: Crianca
    idade: int | None
    responsaveis: list[ResponsavelVista]
    turmas: list[str]


@dataclass
class VinculoVista:
    id: str
    responsavel: str
    celular: str | None
    nome_informado: str
    crianca: str
    responsaveis_atuais: list[str]


def ver_responsavel(r: Responsavel) -> ResponsavelVista:
    return ResponsavelVista(
        r.id, r.nome, r.celular, r.outros_celulares, r.acesso, r.cpf_final, r.conferir
    )


class Gestao(CasosDeUso):
    async def listar_periodos(self, quem: Usuario) -> list[Periodo]:
        self.exigir_equipe(quem)
        return sorted(await self.dados.periodos.listar(), key=lambda p: p.inicio, reverse=True)

    async def criar_periodo(
        self, quem: Usuario, dados: DadosPeriodo, copiar_turmas_de: str | None = None
    ) -> Periodo:
        self.exigir_gestor(quem)
        periodo = self._montar_periodo(novo_uuid(), dados, versao=1)
        modelos = []
        if copiar_turmas_de:
            achado(await self.dados.periodos.obter(copiar_turmas_de), "Período")
            modelos = await self.dados.turmas.listar(periodo_id=copiar_turmas_de)
        await self.dados.periodos.salvar(periodo)
        for modelo in modelos:
            await self.dados.turmas.salvar(
                replace(modelo, id=novo_uuid(), periodo_id=periodo.id, publicada=False)
            )
        await self.registrar(quem, "período criado", periodo.id, periodo.nome)
        return periodo

    async def alterar_periodo(self, quem: Usuario, id: str, dados: DadosPeriodo) -> Periodo:
        self.exigir_gestor(quem)
        antes = achado(await self.dados.periodos.obter(id), "Período")
        mudou_termo = antes.termo_texto != dados.termo_texto
        periodo = self._montar_periodo(id, dados, antes.termo_versao + mudou_termo)
        for cronograma in await self.dados.cronogramas.listar(periodo_id=id):
            cronograma.definir(cronograma.encontros, periodo)  # nenhum encontro pode ficar de fora
        await self.dados.periodos.salvar(periodo)
        await self.registrar(quem, "período alterado", id, periodo.nome)
        return periodo

    def _montar_periodo(self, id: str, dados: DadosPeriodo, versao: int) -> Periodo:
        if not dados.nome.strip():
            raise RegraViolada("Informe o nome do período.")
        return Periodo(
            id,
            dados.nome.strip(),
            dados.inicio,
            dados.fim,
            dados.data_corte_idade or date(dados.inicio.year, 3, 1),
            dados.inscricoes_de,
            dados.inscricoes_ate,
            dados.termo_texto,
            versao,
            dados.convite_link.strip(),
            dados.convite_mensagem.strip(),
        )

    async def listar_turmas(self, quem: Usuario, periodo_id: str) -> list[Turma]:
        self.exigir_gestor(quem)
        turmas = await self.dados.turmas.listar(periodo_id=periodo_id)
        return sorted(turmas, key=lambda t: t.letra)

    async def salvar_turma(
        self, quem: Usuario, dados: DadosTurma, periodo_id: str = "", id: str | None = None
    ) -> Turma:
        self.exigir_gestor(quem)
        antes = achado(await self.dados.turmas.obter(id), "Turma") if id else None
        periodo_id = antes.periodo_id if antes else periodo_id
        achado(await self.dados.periodos.obter(periodo_id), "Período")
        if not dados.letra.strip() or not dados.faixa.strip():
            raise RegraViolada("Informe a letra e a faixa, como em “B - 3-4”.")
        if dados.instrutores_ids:
            membros = await self.dados.equipe.listar(id=set(dados.instrutores_ids), ativo=True)
            if len(membros) != len(set(dados.instrutores_ids)):
                raise RegraViolada("Um dos instrutores não está ativo na equipe.")
        turma = Turma(
            id or novo_uuid(),
            periodo_id,
            dados.letra.strip().upper(),
            dados.faixa.strip(),
            dados.idade_minima,
            dados.idade_maxima,
            dados.vagas,
            list(dict.fromkeys(dados.instrutores_ids)),
            antes.publicada if antes else False,
        )
        await self.dados.turmas.salvar(turma)
        await self.registrar(quem, "turma salva", turma.id, turma.nome)
        return turma

    async def apagar_turma(self, quem: Usuario, id: str) -> None:
        self.exigir_gestor(quem)
        turma = achado(await self.dados.turmas.obter(id), "Turma")
        if await self.dados.inscricoes.listar(turma_id=id) or await self.dados.cronogramas.listar(
            turma_id=id
        ):
            raise Conflito("A turma tem crianças ou cronograma e não pode ser apagada.")
        await self.dados.turmas.apagar(id=id)
        await self.registrar(quem, "turma apagada", id, turma.nome)

    async def publicar_turmas(self, quem: Usuario, periodo_id: str, publicar: bool = True) -> None:
        self.exigir_gestor(quem)
        for turma in await self.dados.turmas.listar(periodo_id=periodo_id):
            turma.publicada = publicar
            await self.dados.turmas.salvar(turma)
        acao = "turmas publicadas" if publicar else "publicação desfeita"
        await self.registrar(quem, acao, periodo_id)

    async def listar_inscricoes(self, quem: Usuario, periodo_id: str) -> list[InscricaoVista]:
        self.exigir_gestor(quem)
        periodo = achado(await self.dados.periodos.obter(periodo_id), "Período")
        inscricoes = await self.dados.inscricoes.listar(periodo_id=periodo_id)
        turmas = {t.id: t for t in await self.dados.turmas.listar(periodo_id=periodo_id)}
        criancas = {
            c.id: c for c in await self.dados.criancas.listar(id={i.crianca_id for i in inscricoes})
        }
        ids = {r for c in criancas.values() for r in c.responsaveis_ids}
        ids |= {i.responsavel_id for i in inscricoes if i.responsavel_id}
        responsaveis = {r.id: r for r in await self.dados.responsaveis.listar(id=ids)}
        vistas = []
        for i in inscricoes:
            c = criancas[i.crianca_id]
            idade = idade_em(c.nascimento, periodo.data_corte_idade) if c.nascimento else None
            turma = turmas.get(i.turma_id) if i.turma_id else None
            contato = next(
                (
                    responsaveis[r]
                    for r in [i.responsavel_id, *c.responsaveis_ids]
                    if r in responsaveis
                ),
                None,
            )
            vistas.append(
                InscricaoVista(
                    i.id,
                    c.id,
                    c.nome,
                    c.nascimento,
                    idade,
                    contato.nome if contato else "",
                    contato.celular if contato else None,
                    i.status,
                    i.turma_id,
                    i.turma_sugerida_id,
                    i.camiseta,
                    turma is not None and idade is not None and not turma.aceita_idade(idade),
                    i.encaixe,
                    c.conferir,
                )
            )
        return sorted(vistas, key=lambda v: chave_texto(v.crianca))

    async def encaixar(self, quem: Usuario, periodo_id: str, gravar: bool) -> list[Proposta]:
        """Propõe turmas para quem ainda não tem. Não mexe em quem já está encaixado."""
        self.exigir_gestor(quem)
        periodo = achado(await self.dados.periodos.obter(periodo_id), "Período")
        inscricoes = await self.dados.inscricoes.listar(periodo_id=periodo_id)
        pendentes = sorted(
            (
                i
                for i in inscricoes
                if i.status in (StatusInscricao.ENVIADA, StatusInscricao.ESPERA)
            ),
            key=lambda i: (i.enviada_em is None, i.enviada_em, i.id),
        )
        criancas = {
            c.id: c for c in await self.dados.criancas.listar(id={i.crianca_id for i in pendentes})
        }
        propostas = propor_encaixe(
            [(i.id, criancas[i.crianca_id].nascimento) for i in pendentes],
            await self.dados.turmas.listar(periodo_id=periodo_id),
            Counter(i.turma_id for i in inscricoes if i.turma_id),
            periodo.data_corte_idade,
        )
        if gravar:
            por_id = {i.id: i for i in pendentes}
            encaixe = Encaixe(ModoEncaixe.AUTOMATICO, quem.id, self.relogio.agora())
            encaixados = 0
            for proposta in propostas:
                if proposta.turma_id:
                    inscricao = por_id[proposta.inscricao_id]
                    antes = inscricao.status
                    inscricao.encaixar(proposta.turma_id, encaixe)
                    # Se alguém moveu a criança enquanto isso, a escolha manual vale.
                    encaixados += await self.dados.inscricoes.salvar_se(inscricao, status=antes)
            await self.registrar(quem, "encaixe automático", periodo_id, f"{encaixados} crianças")
        return propostas

    async def mover(
        self, quem: Usuario, inscricao_id: str, turma_id: str | None, motivo: str = ""
    ) -> None:
        self.exigir_gestor(quem)
        inscricao = achado(await self.dados.inscricoes.obter(inscricao_id), "Inscrição")
        if turma_id is None:
            inscricao.retirar(StatusInscricao.ENVIADA)
            await self.dados.inscricoes.salvar(inscricao)
            await self.registrar(quem, "criança retirada da turma", inscricao_id, motivo)
            return
        turma = achado(await self.dados.turmas.obter(turma_id), "Turma")
        if turma.periodo_id != inscricao.periodo_id:
            raise RegraViolada("A turma é de outro período.")
        if inscricao.turma_id == turma_id:
            return
        periodo = achado(await self.dados.periodos.obter(turma.periodo_id), "Período")
        crianca = achado(await self.dados.criancas.obter(inscricao.crianca_id), "Criança")
        excecoes = []
        if crianca.nascimento and not turma.aceita_idade(
            idade_em(crianca.nascimento, periodo.data_corte_idade)
        ):
            excecoes.append("a idade está fora da faixa")
        ocupadas = len(await self.dados.inscricoes.listar(turma_id=turma_id))
        if turma.vagas is not None and ocupadas >= turma.vagas:
            excecoes.append("a turma está lotada")
        if excecoes and not motivo.strip():
            raise RegraViolada(f"Informe o motivo: {' e '.join(excecoes)}.")
        inscricao.encaixar(
            turma_id,
            Encaixe(ModoEncaixe.MANUAL, quem.id, self.relogio.agora(), motivo.strip()),
        )
        await self.dados.inscricoes.salvar(inscricao)
        await self.registrar(quem, f"criança movida para {turma.nome}", inscricao_id, motivo)

    async def mudar_status(self, quem: Usuario, inscricao_id: str, status: StatusInscricao) -> None:
        self.exigir_gestor(quem)
        if status == StatusInscricao.ENCAIXADA:
            raise RegraViolada("Escolha a turma para encaixar a criança.")
        inscricao = achado(await self.dados.inscricoes.obter(inscricao_id), "Inscrição")
        inscricao.retirar(status)
        await self.dados.inscricoes.salvar(inscricao)
        await self.registrar(quem, f"inscrição {status.value}", inscricao_id)

    async def inscrever(
        self, quem: Usuario, crianca_id: str, periodo_id: str, camiseta: str | None = None
    ) -> None:
        """Inscrição feita pela gestão, inclusive fora do prazo."""
        self.exigir_gestor(quem)
        crianca = achado(await self.dados.criancas.obter(crianca_id), "Criança")
        periodo = achado(await self.dados.periodos.obter(periodo_id), "Período")
        if camiseta and camiseta not in CAMISETAS:
            raise RegraViolada("Escolha um tamanho de camiseta da lista.")
        existentes = await self.dados.inscricoes.listar(
            crianca_id=crianca_id, periodo_id=periodo_id
        )
        if existentes and existentes[0].status != StatusInscricao.CANCELADA:
            raise Conflito(f"{crianca.nome} já está inscrita em {periodo.nome}.")
        turmas = await self.dados.turmas.listar(periodo_id=periodo_id)
        possiveis = (
            turmas_para(crianca.nascimento, periodo.data_corte_idade, turmas)
            if crianca.nascimento
            else []
        )
        inscricao = Inscricao(
            existentes[0].id if existentes else novo_uuid(),
            crianca_id,
            periodo_id,
            crianca.responsaveis_ids[0] if crianca.responsaveis_ids else None,
            StatusInscricao.ENVIADA,
            turma_sugerida_id=possiveis[0].id if possiveis else None,
            camiseta=camiseta,
            enviada_em=self.relogio.agora(),
        )
        await self.dados.inscricoes.salvar(inscricao)
        await self.registrar(quem, "inscrição feita pela gestão", inscricao.id, periodo.nome)

    async def camisetas(self, quem: Usuario, periodo_id: str) -> list[dict]:
        self.exigir_gestor(quem)
        nomes = {t.id: t.nome for t in await self.dados.turmas.listar(periodo_id=periodo_id)}
        contagem = Counter(
            (nomes.get(i.turma_id or "", "Sem turma"), i.camiseta or "Não informada")
            for i in await self.dados.inscricoes.listar(periodo_id=periodo_id)
            if i.status != StatusInscricao.CANCELADA
        )
        ordem = {t: i for i, t in enumerate(CAMISETAS)}
        return [
            {"turma": turma, "tamanho": tamanho, "quantidade": n}
            for (turma, tamanho), n in sorted(
                contagem.items(), key=lambda x: (x[0][0], ordem.get(x[0][1], 99))
            )
        ]

    async def listar_criancas(
        self, quem: Usuario, busca: str = "", so_conferir: bool = False
    ) -> list[CriancaVista]:
        self.exigir_gestor(quem)
        responsaveis = {r.id: r for r in await self.dados.responsaveis.listar()}
        inscricoes = await self.dados.inscricoes.listar()
        turmas = {t.id: t for t in await self.dados.turmas.listar()}
        periodos = {p.id: p for p in await self.dados.periodos.listar()}
        termo = chave_texto(busca)
        vistas = []
        for c in await self.dados.criancas.listar(ativa=True):
            seus = [responsaveis[r] for r in c.responsaveis_ids if r in responsaveis]
            textos = [c.nome, *(r.nome for r in seus), *(r.celular or "" for r in seus)]
            if termo and not any(termo in chave_texto(t) for t in textos):
                continue
            if so_conferir and not c.conferir and not any(r.conferir for r in seus):
                continue
            em_turma = [
                turmas[i.turma_id] for i in inscricoes if i.crianca_id == c.id and i.turma_id
            ]
            vistas.append(
                CriancaVista(
                    c,
                    idade_em(c.nascimento, self.hoje) if c.nascimento else None,
                    [ver_responsavel(r) for r in seus],
                    sorted(f"{periodos[t.periodo_id].nome}: {t.nome}" for t in em_turma),
                )
            )
        return sorted(vistas, key=lambda v: chave_texto(v.crianca.nome))

    async def alterar_crianca(self, quem: Usuario, id: str, dados: DadosCrianca) -> None:
        """Salvar pela gestão encerra as pendências de conferência."""
        self.exigir_gestor(quem)
        crianca = achado(await self.dados.criancas.obter(id), "Criança")
        dados = validar_crianca(dados, self.hoje)
        crianca.nome, crianca.nascimento = dados.nome, dados.nascimento
        crianca.restricoes, crianca.observacoes = dados.restricoes, dados.observacoes
        crianca.conferir = []
        await self.dados.criancas.salvar(crianca)
        await self.registrar(quem, "ficha alterada", id)

    async def arquivar_crianca(self, quem: Usuario, id: str) -> None:
        self.exigir_gestor(quem)
        crianca = achado(await self.dados.criancas.obter(id), "Criança")
        crianca.ativa = False
        await self.dados.criancas.salvar(crianca)
        await self.registrar(quem, "criança arquivada", id)

    async def alterar_responsavel(self, quem: Usuario, id: str, nome: str, celular: str) -> None:
        self.exigir_gestor(quem)
        r = achado(await self.dados.responsaveis.obter(id), "Responsável")
        if not limpar_nome(nome):
            raise RegraViolada("Informe o nome.")
        r.nome, r.celular, r.conferir = limpar_nome(nome), ler_celular(celular), []
        # Depois de conferido, só o celular escolhido dá acesso.
        r.outros_celulares = []
        await self.dados.responsaveis.salvar(r)
        await self.registrar(quem, "dados do responsável alterados", id)

    async def listar_vinculos(self, quem: Usuario) -> list[VinculoVista]:
        self.exigir_gestor(quem)
        vistas = []
        for p in await self.dados.vinculos.listar():
            crianca = await self.dados.criancas.obter(p.crianca_id)
            novo = await self.dados.responsaveis.obter(p.responsavel_id)
            if crianca and novo:
                atuais = await self.dados.responsaveis.listar(id=set(crianca.responsaveis_ids))
                vistas.append(
                    VinculoVista(
                        p.id,
                        novo.nome,
                        novo.celular,
                        p.nome_informado,
                        crianca.nome,
                        [r.nome for r in atuais],
                    )
                )
        return vistas

    async def decidir_vinculo(self, quem: Usuario, id: str, aceitar: bool) -> None:
        self.exigir_gestor(quem)
        pedido: PedidoVinculo = achado(await self.dados.vinculos.obter(id), "Pedido")
        if aceitar:
            crianca = achado(await self.dados.criancas.obter(pedido.crianca_id), "Criança")
            if pedido.responsavel_id not in crianca.responsaveis_ids:
                crianca.responsaveis_ids.append(pedido.responsavel_id)
                await self.dados.criancas.salvar(crianca)
        await self.dados.vinculos.apagar(id=id)
        acao = "vínculo aceito" if aceitar else "vínculo recusado"
        await self.registrar(quem, acao, pedido.crianca_id, pedido.responsavel_id)

    async def ver_historico(self, quem: Usuario, alvo_id: str | None = None) -> list[Historico]:
        self.exigir_gestor(quem)
        filtro = {"alvo_id": alvo_id} if alvo_id else {}
        itens = await self.dados.historico.listar(**filtro)
        return sorted(itens, key=lambda h: h.quando, reverse=True)[:200]
