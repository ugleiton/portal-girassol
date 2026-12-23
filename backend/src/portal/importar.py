"""Comando de importação. Simula por padrão; só grava com --gravar."""

import argparse
import asyncio
from collections import Counter
from pathlib import Path

from pymongo import AsyncMongoClient

from portal.aplicacao.importar_planilhas import ImportarPlanilhas, Resultado
from portal.infra.config import Config
from portal.infra.mongo.cadastros import RepositorioCadastrosMongo
from portal.infra.planilha.leitor_excel import ler_planilha


def montar_relatorio(resultado: Resultado) -> str:
    """Relatório completo, com nomes. Fica só na pasta ignorada pelo Git."""
    linhas = ["# Conferência da importação", "", *resumo(resultado), "", "## Conferir", ""]
    linhas += [f"- {a}" for a in sorted(resultado.avisos)] or ["Nada a conferir."]
    linhas += ["", "## Nomes tratados como a mesma criança", ""]
    linhas += [f"- {u}" for u in sorted(resultado.unidas)] or ["Nenhum."]
    return "\n".join(linhas) + "\n"


def resumo(resultado: Resultado) -> list[str]:
    c = resultado.cadastros
    linhas = [
        f"Crianças: {len(c.criancas)} ({sum(bool(x.conferir) for x in c.criancas)} a conferir)",
        f"Responsáveis: {len(c.responsaveis)}"
        f" ({sum(bool(x.conferir) for x in c.responsaveis)} a conferir)",
    ]
    for periodo in c.periodos:
        inscricoes = [i for i in c.inscricoes if i.periodo_id == periodo.id]
        por_turma = Counter(i.turma_id for i in inscricoes)
        linhas.append(f"Período {periodo.nome}: {len(inscricoes)} inscrições")
        linhas += [f"  {t.nome}: {por_turma[t.id]}" for t in c.turmas if t.periodo_id == periodo.id]
        linhas.append(f"  Sem turma, para o gestor encaixar: {por_turma[None]}")
    return linhas


async def _gravar(caso: ImportarPlanilhas, resultado: Resultado, cliente) -> dict[str, int]:
    async with cliente:
        return await caso.gravar(resultado)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pasta", type=Path, default=Path("../dados"))
    parser.add_argument("--relatorio", type=Path, default=Path("../dados/relatorio-importacao.md"))
    parser.add_argument("--gravar", action="store_true", help="grava no banco após simular")
    args = parser.parse_args()

    arquivos = sorted(args.pasta.glob("*.xlsx"))
    if not arquivos:
        parser.error(f"nenhuma planilha .xlsx em {args.pasta}")
    resultado = ImportarPlanilhas().simular([ler_planilha(a) for a in arquivos])
    args.relatorio.write_text(montar_relatorio(resultado), encoding="utf-8")
    print(*resumo(resultado), sep="\n")
    print(f"Relatório com os nomes: {args.relatorio.resolve()}")
    if not args.gravar:
        print("Simulação: nada foi gravado. Use --gravar para importar.")
        return

    async def executar() -> dict[str, int]:
        config = Config()
        cliente = AsyncMongoClient(config.mongo_url, serverSelectionTimeoutMS=5000)
        caso = ImportarPlanilhas(RepositorioCadastrosMongo(cliente, config.mongo_banco))
        return await _gravar(caso, resultado, cliente)

    print("Incluídos:", asyncio.run(executar()))


if __name__ == "__main__":
    main()
