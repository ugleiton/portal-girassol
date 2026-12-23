"""Lê as planilhas exportadas do formulário de inscrição."""

import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from portal.aplicacao.portas import GrupoPlanilha, PlanilhaAno, RegistroPlanilha
from portal.dominio.valores import chave_texto

FUSO = ZoneInfo("America/Sao_Paulo")
ABA_RESPOSTAS = "Respostas ao formulário 1"
ABA_TRATADA = "Formatado"
ABA_GRUPOS = "Config"


def ler_planilha(caminho: Path) -> PlanilhaAno:
    achado = re.search(r"20\d\d", caminho.name)
    if not achado:
        raise ValueError(f"O nome do arquivo precisa ter o ano: {caminho.name}")
    ano = int(achado[0])
    livro = load_workbook(caminho, data_only=True, read_only=True)
    try:
        faltando = {ABA_RESPOSTAS, ABA_TRATADA, ABA_GRUPOS} - set(livro.sheetnames)
        if faltando:
            raise ValueError(f"{caminho.name} não tem as abas: {', '.join(sorted(faltando))}")
        grupos = [
            GrupoPlanilha(int(linha[0]), texto_grupo(linha[1]))
            for linha in livro[ABA_GRUPOS].iter_rows(values_only=True)
            if len(linha) > 1 and linha[0] is not None and linha[1]
        ]
        planilha = PlanilhaAno(ano, grupos, [])
        _ler_respostas(list(livro[ABA_RESPOSTAS].iter_rows(values_only=True)), planilha)
        _ler_tratada(list(livro[ABA_TRATADA].iter_rows(values_only=True)), planilha)
    finally:
        livro.close()
    return planilha


def _ler_respostas(linhas: list[tuple], planilha: PlanilhaAno) -> None:
    cabecalho = [chave_texto(str(c or "")) for c in linhas[0]]

    def coluna(inicio: str) -> int:
        return next(i for i, c in enumerate(cabecalho) if c.startswith(inicio))

    quando, responsavel, telefone = (
        coluna("carimbo"),
        coluna("nome completo do responsavel"),
        coluna("telefone do responsavel"),
    )
    restricao, observacao = coluna("informe se a crianca"), coluna("compartilhe conosco")
    aceite = next(i for i, c in enumerate(cabecalho) if "aceito os termos" in c)
    colunas_crianca = [
        i
        for i, c in enumerate(cabecalho)
        if c.startswith("nome completo") and i != responsavel
    ]
    for numero, linha in enumerate(linhas[1:], start=2):
        if not linha[responsavel]:
            continue
        criancas = []
        for i in colunas_crianca:
            if linha[i] and linha[i + 1]:
                criancas.append(i)
            elif linha[i] or linha[i + 1]:
                planilha.avisos.append(
                    f"{planilha.ano}, resposta da linha {numero}: criança ignorada por falta de "
                    f"{'data de nascimento' if linha[i] else 'nome'}"
                )
        for i in criancas:
            tem_camiseta = i + 2 < len(cabecalho) and "camiseta" in cabecalho[i + 2]
            planilha.registros.append(
                RegistroPlanilha(
                    ano=planilha.ano,
                    linha=numero,
                    tratado=False,
                    crianca=texto(linha[i]),
                    nascimento=ler_data(linha[i + 1]),
                    nascimento_original=_data_original(linha[i + 1]),
                    responsavel=texto(linha[responsavel]),
                    celular=texto(linha[telefone]),
                    camiseta=texto(linha[i + 2]) or None if tem_camiseta else None,
                    restricoes=texto(linha[restricao]),
                    observacoes=texto(linha[observacao]),
                    aceite=chave_texto(texto(linha[aceite])) == "sim",
                    enviado_em=_com_fuso(linha[quando]),
                    irmaos_na_linha=len(criancas) - 1,
                )
            )


def _ler_tratada(linhas: list[tuple], planilha: PlanilhaAno) -> None:
    for numero, linha in enumerate(linhas[2:], start=3):
        if not linha[1]:
            continue
        planilha.registros.append(
            RegistroPlanilha(
                ano=planilha.ano,
                linha=numero,
                tratado=True,
                crianca=texto(linha[1]),
                nascimento=ler_data(linha[2]),
                nascimento_original=_data_original(linha[2]),
                responsavel=texto(linha[4]),
                celular=texto(linha[5]),
                grupo=texto_grupo(linha[7]) or None,
            )
        )


def texto(valor: object) -> str:
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return "" if valor is None else str(valor).strip()


def texto_grupo(valor: object) -> str:
    """O Excel lê "3-4" como 3 de abril; aqui a troca é desfeita."""
    if isinstance(valor, date):
        return f"{valor.day}-{valor.month}"
    return texto(valor)


def ler_data(valor: object) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    achado = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{1,4})", texto(valor))
    if not achado:
        return None
    dia, mes, ano = map(int, achado.groups())
    if mes > 12 >= dia:  # digitado como mês/dia
        dia, mes = mes, dia
    try:
        return date(ano + 2000 if ano < 100 else ano, mes, dia)
    except ValueError:
        return None


def _data_original(valor: object) -> str:
    return f"{valor:%d/%m/%Y}" if isinstance(valor, datetime) else texto(valor)


def _com_fuso(valor: object) -> datetime | None:
    return valor.replace(tzinfo=FUSO) if isinstance(valor, datetime) else None
