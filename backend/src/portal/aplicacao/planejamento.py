"""Temas, cronograma do período e planos de aula."""

from dataclasses import dataclass, field, replace
from datetime import date, time, timedelta

from portal.aplicacao.base import CasosDeUso, Usuario, achado, novo_uuid
from portal.dominio.entidades import (
    Cronograma,
    Encontro,
    Momento,
    PlanoAula,
    StatusPlano,
    Tema,
    TipoEncontro,
)
from portal.dominio.erros import Conflito, NaoEncontrado, RegraViolada, SemPermissao


@dataclass
class DadosTema:
    titulo: str
    descricao: str = ""
    idade_sugerida: str = ""
    links: list[str] = field(default_factory=list)
    arquivado: bool = False


@dataclass
class DadosEncontro:
    data: date
    inicio: time
    fim: time
    tipo: TipoEncontro
    tema_id: str
    cancelado: bool = False
    id: str | None = None


@dataclass
class EncontroVista:
    id: str
    data: date
    inicio: time
    fim: time
    tipo: TipoEncontro
    tema_id: str
    tema: str
    cancelado: bool
    chamada_feita: bool


@dataclass
class CronogramaVista:
    turma_id: str
    turma: str
    periodo: str
    publicado: bool
    encontros: list[EncontroVista]


@dataclass
class DadosPlano:
    objetivo: str = ""
    momentos: list[Momento] = field(default_factory=list)
    materiais: list[str] = field(default_factory=list)
    observacoes: str = ""
    status: StatusPlano = StatusPlano.RASCUNHO


@dataclass
class PlanoVista:
    plano: PlanoAula
    tema: str
    turma: str
    periodo: str
    autor: str
    data: date | None
    inicio: time | None
    fim: time | None
    minutos_do_encontro: int | None
    pode_editar: bool


class Planejamento(CasosDeUso):
    # Temas

    async def listar_temas(self, quem: Usuario, arquivados: bool = False) -> list[Tema]:
        self.exigir_equipe(quem)
        temas = await self.dados.temas.listar()
        return sorted((t for t in temas if arquivados or not t.arquivado), key=lambda t: t.titulo)

    async def salvar_tema(self, quem: Usuario, dados: DadosTema, id: str | None = None) -> Tema:
        self.exigir_gestor(quem)
        if id:
            achado(await self.dados.temas.obter(id), "Tema")
        if not dados.titulo.strip():
            raise RegraViolada("Informe o título do tema.")
        links = [x.strip() for x in dados.links if x.strip()]
        if any(not x.startswith(("https://", "http://")) for x in links):
            raise RegraViolada("Os links precisam começar com https://")
        tema = Tema(
            id or novo_uuid(),
            dados.titulo.strip(),
            dados.descricao.strip(),
            dados.idade_sugerida.strip(),
            links,
            dados.arquivado,
        )
        await self.dados.temas.salvar(tema)
        return tema

    # Cronograma

    async def ver_cronograma(self, quem: Usuario, turma_id: str) -> CronogramaVista:
        turma = await self.turma_permitida(quem, turma_id)
        periodo = achado(await self.dados.periodos.obter(turma.periodo_id), "Período")
        cronograma = await self._cronograma(turma_id)
        visivel = cronograma is not None and (cronograma.publicado or quem.gestor)
        encontros = cronograma.encontros if cronograma and visivel else []
        temas = {t.id: t.titulo for t in await self.dados.temas.listar()}
        feitas = {c.encontro_id for c in await self.dados.chamadas.listar(turma_id=turma_id)}
        return CronogramaVista(
            turma_id,
            turma.nome,
            periodo.nome,
            bool(cronograma and cronograma.publicado),
            [
                EncontroVista(
                    e.id,
                    e.data,
                    e.inicio,
                    e.fim,
                    e.tipo,
                    e.tema_id,
                    temas.get(e.tema_id, ""),
                    e.cancelado,
                    e.id in feitas,
                )
                for e in encontros
            ],
        )

    async def cronogramas_do_periodo(self, quem: Usuario, periodo_id: str) -> list[CronogramaVista]:
        """Um por turma que a pessoa alcança, mesmo as que ainda não têm encontros."""
        self.exigir_equipe(quem)
        achado(await self.dados.periodos.obter(periodo_id), "Período")
        filtro = {} if quem.gestor else {"instrutores_ids": quem.id, "publicada": True}
        turmas = await self.dados.turmas.listar(periodo_id=periodo_id, **filtro)
        turmas.sort(key=lambda t: t.letra)
        return [await self.ver_cronograma(quem, t.id) for t in turmas]

    async def salvar_cronograma(
        self, quem: Usuario, turma_id: str, encontros: list[DadosEncontro], publicado: bool
    ) -> None:
        self.exigir_gestor(quem)
        turma = achado(await self.dados.turmas.obter(turma_id), "Turma")
        periodo = achado(await self.dados.periodos.obter(turma.periodo_id), "Período")
        atual = await self._cronograma(turma_id)
        antigos = {e.id: e for e in atual.encontros} if atual else {}
        if any(e.id and e.id not in antigos for e in encontros):
            raise Conflito("O cronograma mudou. Recarregue a página antes de salvar.")
        novos = [
            Encontro(e.id or novo_uuid(), e.data, e.inicio, e.fim, e.tipo, e.tema_id, e.cancelado)
            for e in encontros
        ]
        temas = {t.id for t in await self.dados.temas.listar(id={e.tema_id for e in novos})}
        if any(e.tema_id not in temas for e in novos):
            raise RegraViolada("Escolha o tema de cada encontro.")
        await self._proteger_usados(antigos, novos)
        cronograma = Cronograma(
            atual.id if atual else novo_uuid(),
            turma_id,
            periodo.id,
            publicado=publicado,
            copiado_de=atual.copiado_de if atual else None,
        )
        cronograma.definir(novos, periodo)
        await self.dados.cronogramas.salvar(cronograma)
        await self.registrar(quem, "cronograma salvo", cronograma.id, turma.nome)

    async def _proteger_usados(self, antigos: dict[str, Encontro], novos: list[Encontro]) -> None:
        por_id = {e.id: e for e in novos}
        ids = set(antigos)
        com_chamada = {c.encontro_id for c in await self.dados.chamadas.listar(encontro_id=ids)}
        com_plano = {p.encontro_id for p in await self.dados.planos.listar(encontro_id=ids)}
        for id, antigo in antigos.items():
            novo = por_id.get(id)
            dia = f"{antigo.data:%d/%m}"
            if id in com_chamada and (novo is None or novo.data != antigo.data or novo.cancelado):
                raise Conflito(f"O encontro de {dia} já tem chamada e não pode sair nem mudar.")
            if id in com_plano and novo is None:
                raise Conflito(f"O encontro de {dia} já tem plano de aula. Marque como cancelado.")
            if id in com_plano and novo and novo.tema_id != antigo.tema_id:
                raise Conflito(f"O encontro de {dia} já tem plano de aula sobre o tema atual.")

    async def copiar_cronograma(self, quem: Usuario, origem_id: str, destino_id: str) -> int:
        """Copia para outra turma. Devolve quantas datas ficaram fora do período.

        Em outro período, as datas andam em semanas inteiras, para manter o dia da semana.
        """
        self.exigir_gestor(quem)
        origem = achado(await self._cronograma(origem_id), "Cronograma de origem")
        destino = achado(await self.dados.turmas.obter(destino_id), "Turma")
        existente = await self._cronograma(destino_id)
        if existente and existente.encontros:
            raise Conflito("A turma já tem cronograma. Apague os encontros antes de copiar.")
        de = achado(await self.dados.periodos.obter(origem.periodo_id), "Período")
        para = achado(await self.dados.periodos.obter(destino.periodo_id), "Período")
        passo = timedelta(weeks=round((para.inicio - de.inicio).days / 7))
        copias = [
            replace(e, id=novo_uuid(), data=e.data + passo)
            for e in origem.encontros
            if not e.cancelado
        ]
        dentro = [e for e in copias if para.inicio <= e.data <= para.fim]
        cronograma = Cronograma(
            existente.id if existente else novo_uuid(),
            destino_id,
            para.id,
            copiado_de=origem.id,
        )
        cronograma.definir(dentro, para)
        await self.dados.cronogramas.salvar(cronograma)
        await self.registrar(quem, "cronograma copiado", cronograma.id, destino.nome)
        return len(copias) - len(dentro)

    # Planos de aula

    async def listar_planos(
        self,
        quem: Usuario,
        tema_id: str | None = None,
        so_meus: bool = False,
        turma_id: str | None = None,
    ) -> list[PlanoVista]:
        """Planos prontos de todos e rascunhos do próprio autor."""
        self.exigir_equipe(quem)
        filtro = {"tema_id": tema_id} if tema_id else {}
        if turma_id:
            await self.turma_permitida(quem, turma_id)
            filtro["turma_id"] = turma_id
        planos = [
            p
            for p in await self.dados.planos.listar(**filtro)
            if p.autor_id == quem.id or (p.status == StatusPlano.PRONTO and not so_meus)
        ]
        vistas = await self._ver_planos(quem, planos)
        return sorted(vistas, key=lambda v: v.data or date.min, reverse=True)

    async def ver_plano(self, quem: Usuario, id: str) -> PlanoVista:
        self.exigir_equipe(quem)
        plano = await self._plano_visivel(quem, id)
        return (await self._ver_planos(quem, [plano]))[0]

    async def criar_plano(
        self, quem: Usuario, turma_id: str, encontro_id: str, copiar_de: str | None = None
    ) -> PlanoAula:
        turma = await self.turma_permitida(quem, turma_id)
        cronograma = await self._cronograma(turma.id)
        encontro = next(
            (e for e in (cronograma.encontros if cronograma else []) if e.id == encontro_id), None
        )
        if encontro is None or encontro.cancelado:
            raise RegraViolada("Escolha uma data válida do cronograma.")
        plano = PlanoAula(novo_uuid(), encontro.tema_id, turma_id, encontro_id, quem.id)
        if copiar_de:
            modelo = await self._plano_visivel(quem, copiar_de)
            if modelo.tema_id != encontro.tema_id:
                raise RegraViolada("O plano escolhido é de outro tema.")
            plano = replace(
                plano,
                objetivo=modelo.objetivo,
                momentos=[replace(m) for m in modelo.momentos],
                materiais=list(modelo.materiais),
                observacoes=modelo.observacoes,
                copiado_de=modelo.id,
            )
        await self.dados.planos.salvar(plano)
        return plano

    async def salvar_plano(self, quem: Usuario, id: str, dados: DadosPlano) -> None:
        plano = await self._meu_plano(quem, id)
        momentos = [m for m in dados.momentos if m.titulo.strip()]
        if any(m.minutos < 1 for m in momentos):
            raise RegraViolada("Cada momento precisa de ao menos um minuto.")
        await self.dados.planos.salvar(
            replace(
                plano,
                objetivo=dados.objetivo.strip(),
                momentos=momentos,
                materiais=[m.strip() for m in dados.materiais if m.strip()],
                observacoes=dados.observacoes.strip(),
                status=dados.status,
            )
        )

    async def apagar_plano(self, quem: Usuario, id: str) -> None:
        plano = await self._meu_plano(quem, id)
        await self.dados.planos.apagar(id=plano.id)

    async def _meu_plano(self, quem: Usuario, id: str) -> PlanoAula:
        self.exigir_equipe(quem)
        plano = await self._plano_visivel(quem, id)
        if plano.autor_id != quem.id:
            raise SemPermissao("Só quem criou o plano pode alterar. Faça uma cópia para usar.")
        return plano

    async def _plano_visivel(self, quem: Usuario, id: str) -> PlanoAula:
        plano = await self.dados.planos.obter(id)
        if plano is None or (plano.status != StatusPlano.PRONTO and plano.autor_id != quem.id):
            raise NaoEncontrado("Plano de aula: não encontramos esse registro.")
        return plano

    async def _ver_planos(self, quem: Usuario, planos: list[PlanoAula]) -> list[PlanoVista]:
        temas = {t.id: t.titulo for t in await self.dados.temas.listar()}
        turmas = {t.id: t for t in await self.dados.turmas.listar(id={p.turma_id for p in planos})}
        periodos = {p.id: p.nome for p in await self.dados.periodos.listar()}
        autores = {m.id: m.nome for m in await self.dados.equipe.listar()}
        encontros = {
            e.id: e
            for c in await self.dados.cronogramas.listar(turma_id=set(turmas))
            for e in c.encontros
        }
        vistas = []
        for p in planos:
            e, turma = encontros.get(p.encontro_id), turmas.get(p.turma_id)
            vistas.append(
                PlanoVista(
                    p,
                    temas.get(p.tema_id, ""),
                    turma.nome if turma else "",
                    periodos.get(turma.periodo_id, "") if turma else "",
                    autores.get(p.autor_id, ""),
                    e.data if e else None,
                    e.inicio if e else None,
                    e.fim if e else None,
                    e.minutos if e else None,
                    p.autor_id == quem.id,
                )
            )
        return vistas

    async def _cronograma(self, turma_id: str) -> Cronograma | None:
        return next(iter(await self.dados.cronogramas.listar(turma_id=turma_id)), None)
