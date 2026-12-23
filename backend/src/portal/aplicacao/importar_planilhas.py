"""Une as planilhas de inscrição de vários anos em uma base de cadastros."""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from uuid import NAMESPACE_URL, uuid5

from portal.aplicacao.portas import (
    Cadastros,
    PlanilhaAno,
    RegistroPlanilha,
    RepositorioCadastros,
)
from portal.dominio.encaixe import idade_em, turmas_para
from portal.dominio.entidades import (
    Crianca,
    Encaixe,
    Inscricao,
    ModoEncaixe,
    Periodo,
    Responsavel,
    StatusInscricao,
    Turma,
)
from portal.dominio.identidade import (
    Identificacao,
    celulares_proximos,
    parecido,
    semelhanca,
)
from portal.dominio.valores import (
    Celulares,
    chave_texto,
    ler_camiseta,
    ler_celulares,
    limpar_nome,
    resposta_negativa,
)

PRIMEIRO_INSTANTE = datetime.min.replace(tzinfo=UTC)
ULTIMO_INSTANTE = datetime.max.replace(tzinfo=UTC)
IDADE_LIMITE = 17
IDADE_MAXIMA_ULTIMA_TURMA = 15


def novo_id(*partes: object) -> str:
    """Mesma origem, mesmo id: importar de novo não duplica."""
    return str(uuid5(NAMESPACE_URL, "portal-girassol/" + "/".join(map(str, partes))))


@dataclass
class Resultado:
    cadastros: Cadastros
    avisos: list[str] = field(default_factory=list)
    unidas: list[str] = field(default_factory=list)


@dataclass
class _Grupo:
    """Registros que falam da mesma criança."""

    registros: list[tuple[RegistroPlanilha, Celulares]] = field(default_factory=list)

    def semelhanca(self, registro: RegistroPlanilha, celulares: Celulares) -> float:
        # Irmãos na mesma resposta nunca são a mesma criança.
        if any(_mesma_resposta(r, registro) for r, _ in self.registros):
            return 0
        novo = _identificar(registro, celulares)
        return max(semelhanca(_identificar(r, c), novo) for r, c in self.registros)

    def mais_confiaveis(self) -> list[RegistroPlanilha]:
        """Do mais recente ao mais antigo; no mesmo ano, a aba revisada primeiro."""
        return sorted(
            (r for r, _ in self.registros),
            key=lambda r: (r.ano, r.tratado, r.enviado_em or PRIMEIRO_INSTANTE),
            reverse=True,
        )


def _identificar(registro: RegistroPlanilha, celulares: Celulares) -> Identificacao:
    # Sem celular válido, o nome do responsável serve de contato.
    contato = celulares.numeros or (chave_texto(registro.responsavel),)
    return Identificacao(registro.crianca, registro.nascimento, contato)


def _mesma_resposta(a: RegistroPlanilha, b: RegistroPlanilha) -> bool:
    return (a.ano, a.tratado, a.linha) == (b.ano, b.tratado, b.linha)


class ImportarPlanilhas:
    def __init__(self, repositorio: RepositorioCadastros | None = None) -> None:
        self._repositorio = repositorio

    async def gravar(self, resultado: Resultado) -> dict[str, int]:
        if self._repositorio is None:
            raise RuntimeError("Nenhum repositório configurado para gravar.")
        return await self._repositorio.incluir_novos(resultado.cadastros)

    def simular(self, planilhas: list[PlanilhaAno]) -> Resultado:
        resultado = Resultado(Cadastros())
        for planilha in sorted(planilhas, key=lambda p: p.ano):
            resultado.avisos += planilha.avisos
            periodo, turmas = _montar_periodo(planilha)
            resultado.cadastros.periodos.append(periodo)
            resultado.cadastros.turmas += turmas
        grupos = _agrupar([r for p in planilhas for r in p.registros])
        responsaveis_por_grupo = _montar_responsaveis(grupos, resultado)
        for grupo, responsaveis in zip(grupos, responsaveis_por_grupo, strict=True):
            _montar_crianca(grupo, responsaveis, resultado)
        return resultado


def _montar_periodo(planilha: PlanilhaAno) -> tuple[Periodo, list[Turma]]:
    ano = planilha.ano
    periodo = Periodo(
        id=novo_id("periodo", ano),
        nome=str(ano),
        inicio=date(ano, 1, 1),
        fim=date(ano, 12, 31),
        data_corte_idade=date(ano, 3, 1),
    )
    grupos = sorted(planilha.grupos, key=lambda g: g.idade_minima)
    turmas = []
    for i, grupo in enumerate(grupos):
        letra = chr(ord("A") + i)
        faixa = re.sub(r"^[A-Z]\s*-\s*", "", grupo.nome.strip())
        ultima = i == len(grupos) - 1
        final_da_faixa = re.search(r"-(\d+)$", faixa)
        if not ultima:
            maxima = grupos[i + 1].idade_minima - 1
        else:
            maxima = int(final_da_faixa[1]) if final_da_faixa else IDADE_MAXIMA_ULTIMA_TURMA
        turmas.append(
            Turma(
                id=novo_id("turma", ano, letra),
                periodo_id=periodo.id,
                letra=letra,
                faixa="Bebês" if chave_texto(faixa) == "bebes" else faixa,
                idade_minima=grupo.idade_minima,
                idade_maxima=maxima,
                publicada=True,
            )
        )
    return periodo, turmas


def _agrupar(registros: list[RegistroPlanilha]) -> list[_Grupo]:
    # Respostas primeiro, em ordem de envio: a primeira resposta define o id da criança e
    # continua sendo a primeira quando a planilha recebe linhas novas.
    ordenados = sorted(
        registros, key=lambda r: (r.tratado, r.enviado_em or ULTIMO_INSTANTE, r.ano, r.linha)
    )
    grupos: list[_Grupo] = []
    for registro in ordenados:
        celulares = ler_celulares(registro.celular)
        melhor = max(grupos, key=lambda g: g.semelhanca(registro, celulares), default=None)
        if melhor is None or melhor.semelhanca(registro, celulares) == 0:
            melhor = _Grupo()
            grupos.append(melhor)
        melhor.registros.append((registro, celulares))
    return grupos


@dataclass
class _Contato:
    """Registros do mesmo responsável."""

    itens: list[tuple[RegistroPlanilha, Celulares]] = field(default_factory=list)
    criancas: set[int] = field(default_factory=set)

    def e_o_mesmo(self, registro: RegistroPlanilha, celulares: Celulares, crianca: int) -> bool:
        nome = chave_texto(registro.responsavel)
        for outro, outros in self.itens:
            if set(celulares.numeros) & set(outros.numeros):
                return True
            mesmo_nome = chave_texto(outro.responsavel) == nome
            if crianca in self.criancas and (
                mesmo_nome or celulares_proximos(celulares.numeros, outros.numeros)
            ):
                return True
            if mesmo_nome and not celulares.numeros and not outros.numeros:
                return True
        return False


def _montar_responsaveis(grupos: list[_Grupo], resultado: Resultado) -> list[list[Responsavel]]:
    nomes_de_criancas = {
        chave_texto(r.crianca) for g in grupos for r, _ in g.registros if r.crianca
    }
    contatos: list[_Contato] = []
    for indice, grupo in enumerate(grupos):
        for registro, celulares in grupo.registros:
            iguais = [c for c in contatos if c.e_o_mesmo(registro, celulares, indice)]
            alvo = iguais[0] if iguais else _Contato()
            if not iguais:
                contatos.append(alvo)
            for repetido in iguais[1:]:
                alvo.itens += repetido.itens
                alvo.criancas |= repetido.criancas
                contatos.remove(repetido)
            alvo.itens.append((registro, celulares))
            alvo.criancas.add(indice)

    por_grupo: list[list[Responsavel]] = [[] for _ in grupos]
    for contato in contatos:
        responsavel = _montar_responsavel(contato, nomes_de_criancas)
        resultado.cadastros.responsaveis.append(responsavel)
        resultado.avisos += [f"Responsável {responsavel.nome}: {a}" for a in responsavel.conferir]
        for indice in contato.criancas:
            por_grupo[indice].append(responsavel)
    return por_grupo


def _montar_responsavel(contato: _Contato, nomes_de_criancas: set[str]) -> Responsavel:
    conferir: list[str] = []
    itens = sorted(contato.itens, key=lambda i: (i[0].ano, i[0].tratado, i[0].linha), reverse=True)
    nomes = [limpar_nome(r.responsavel) for r, _ in itens]
    adultos = [n for n in nomes if chave_texto(n) not in nomes_de_criancas]
    nome = (adultos or nomes)[0]
    if not adultos:
        conferir.append("o nome informado é o da própria criança")
    primeiro = chave_texto(nome).split()[:1] or [""]
    diferentes = sorted(
        {n for n in adultos if parecido((chave_texto(n).split() or [""])[0], primeiro[0]) < 0.6}
    )
    if diferentes:
        conferir.append(f"mesmo celular com outro nome: {', '.join(diferentes)}")

    usos = Counter(n for _, c in itens for n in c.numeros)
    # O mais usado vence, porque o erro de digitação costuma aparecer uma vez só.
    numeros = sorted(usos, key=lambda n: -usos[n])
    if len(numeros) > 1:
        conferir.append("mais de um celular; confirmar qual é o de acesso")
    for aviso in sorted({c.aviso for _, c in itens if c.aviso and "dois números" not in c.aviso}):
        if numeros and aviso == "celular inválido":
            continue
        conferir.append(aviso)
    antigo = min(itens, key=lambda i: (i[0].ano, i[0].tratado, i[0].linha))
    chave = antigo[1].numeros[0] if antigo[1].numeros else chave_texto(antigo[0].responsavel)
    return Responsavel(
        id=novo_id("responsavel", chave),
        nome=nome,
        celular=numeros[0] if numeros else None,
        outros_celulares=numeros[1:],
        conferir=conferir,
    )


def _montar_crianca(grupo: _Grupo, responsaveis: list[Responsavel], resultado: Resultado) -> None:
    primeiro, celulares = grupo.registros[0]
    registros = grupo.mais_confiaveis()
    conferir: list[str] = []
    nascimento = _escolher_nascimento(registros, conferir)
    crianca = Crianca(
        id=novo_id("crianca", primeiro.ano, chave_texto(primeiro.crianca), *celulares.numeros[:1]),
        nome=limpar_nome(registros[0].crianca),
        nascimento=nascimento,
        responsaveis_ids=[r.id for r in responsaveis],
        restricoes=_juntar(r.restricoes for r in registros),
        observacoes=_juntar(r.observacoes for r in registros),
        conferir=conferir,
    )
    if any(r.irmaos_na_linha and not resposta_negativa(r.restricoes) for r in registros):
        conferir.append("restrição informada junto com a dos irmãos; confirmar de quem é")
    ultimas = [r for r in registros if not r.tratado and r.ano == registros[0].ano]
    if crianca.restricoes and ultimas and all(resposta_negativa(r.restricoes) for r in ultimas):
        conferir.append("restrição de ano anterior não aparece na resposta mais recente")

    nomes = {chave_texto(r.crianca): limpar_nome(r.crianca) for r in registros}
    if len(nomes) > 1:
        resultado.unidas.append(" = ".join(sorted(nomes.values())))
    for ano in sorted({r.ano for r in registros}):
        do_ano = [r for r in registros if r.ano == ano]
        resultado.cadastros.inscricoes.append(
            _montar_inscricao(crianca, do_ano, responsaveis, resultado.cadastros, conferir)
        )
    resultado.cadastros.criancas.append(crianca)
    resultado.avisos += [f"Criança {crianca.nome}: {a}" for a in conferir]


def _escolher_nascimento(registros: list[RegistroPlanilha], conferir: list[str]) -> date | None:
    envios = [r.enviado_em.date() for r in registros if r.enviado_em]
    limite = max(envios) if envios else date(registros[0].ano, 12, 31)

    def plausivel(data: date) -> bool:
        # Data do próprio preenchimento é engano comum no formulário.
        return data <= limite - timedelta(days=30) and idade_em(data, limite) <= IDADE_LIMITE

    datas = [r.nascimento for r in registros if r.nascimento]
    validas = [d for d in datas if plausivel(d)]
    escolhida = validas[0] if validas else None
    distintas = list(dict.fromkeys(datas))
    if escolhida is None:
        originais = ", ".join(sorted({r.nascimento_original for r in registros}))
        conferir.append(f"nascimento inválido ({originais or 'em branco'})")
    elif len(distintas) > 1:
        outras = ", ".join(f"{d:%d/%m/%Y}" for d in distintas if d != escolhida)
        conferir.append(f"nascimento usado {escolhida:%d/%m/%Y}; também aparece {outras}")
    return escolhida


def _juntar(textos) -> str:
    """Une respostas diferentes. Nenhuma restrição é descartada."""
    unicos = {chave_texto(t): " ".join(t.split()) for t in textos if not resposta_negativa(t)}
    return " / ".join(unicos.values())


def _montar_inscricao(
    crianca: Crianca,
    registros: list[RegistroPlanilha],
    responsaveis: list[Responsavel],
    cadastros: Cadastros,
    conferir: list[str],
) -> Inscricao:
    ano = registros[0].ano
    periodo = next(p for p in cadastros.periodos if p.nome == str(ano))
    turmas = [t for t in cadastros.turmas if t.periodo_id == periodo.id]
    grupo = next((r.grupo for r in registros if r.grupo), None)
    turma = _achar_turma(grupo, turmas) if grupo else None
    if grupo and turma is None:
        conferir.append(f"grupo desconhecido em {ano}: {grupo}")

    possiveis = (
        turmas_para(crianca.nascimento, periodo.data_corte_idade, turmas)
        if crianca.nascimento
        else []
    )
    if turma and possiveis and turma not in possiveis:
        conferir.append(f"em {ano} está em {turma.nome}, mas a idade indica {possiveis[0].nome}")
    camisetas = [r.camiseta for r in registros if r.camiseta]
    tamanho = next((t for t in map(ler_camiseta, camisetas) if t), None)
    if camisetas and tamanho is None:
        conferir.append(f"tamanho de camiseta não reconhecido: {camisetas[0]}")
    envios = [r.enviado_em for r in registros if r.enviado_em]
    return Inscricao(
        id=novo_id("inscricao", crianca.id, periodo.id),
        crianca_id=crianca.id,
        periodo_id=periodo.id,
        responsavel_id=responsaveis[0].id if responsaveis else None,
        status=StatusInscricao.ENCAIXADA if turma else StatusInscricao.ENVIADA,
        turma_id=turma.id if turma else None,
        encaixe=Encaixe(ModoEncaixe.PLANILHA) if turma else None,
        turma_sugerida_id=possiveis[0].id if possiveis and not turma else None,
        camiseta=tamanho,
        enviada_em=max(envios) if envios else None,
        termo_aceito=any(r.aceite for r in registros),
    )


def _achar_turma(grupo: str, turmas: list[Turma]) -> Turma | None:
    chave = chave_texto(grupo)
    return next((t for t in turmas if chave in (chave_texto(t.nome), chave_texto(t.faixa))), None)
