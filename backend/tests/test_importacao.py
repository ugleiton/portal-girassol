from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

from openpyxl import Workbook

from portal.aplicacao.importar_planilhas import ImportarPlanilhas
from portal.aplicacao.portas import GrupoPlanilha, PlanilhaAno, RegistroPlanilha
from portal.dominio.entidades import StatusInscricao
from portal.infra.planilha.leitor_excel import ler_data, ler_planilha, texto_grupo

EXEMPLO = Path(__file__).parents[2] / "docs/modelos/inscricoes-2026-exemplo.xlsx"

GRUPOS = [
    GrupoPlanilha(0, "A - Bebes"),
    GrupoPlanilha(3, "B - 3-4"),
    GrupoPlanilha(5, "C - 5-15"),
]


def registro(crianca="Bia Moreira", nascimento=date(2019, 5, 14), ano=2026, **extras):
    base = RegistroPlanilha(
        ano=ano,
        linha=2,
        tratado=False,
        crianca=crianca,
        nascimento=nascimento,
        nascimento_original=str(nascimento),
        responsavel="Clara Moreira",
        celular="64900000001",
        enviado_em=datetime(ano, 2, 1, tzinfo=UTC),
    )
    return replace(base, **extras)


def simular(*registros):
    anos = sorted({r.ano for r in registros})
    planilhas = [PlanilhaAno(a, GRUPOS, [r for r in registros if r.ano == a]) for a in anos]
    return ImportarPlanilhas().simular(planilhas)


def test_mesma_crianca_em_dois_anos_vira_um_cadastro_com_duas_inscricoes():
    c = simular(registro(ano=2025), registro("Bia Moreira Lins", ano=2026)).cadastros
    assert [x.nome for x in c.criancas] == ["Bia Moreira Lins"]
    assert len(c.inscricoes) == 2
    assert len(c.responsaveis) == 1


def test_gemeos_na_mesma_resposta_nao_sao_unidos():
    c = simular(registro("Maria Clara Lins"), registro("Maria Alice Lins")).cadastros
    assert len(c.criancas) == 2


def test_gemeos_repetidos_em_outra_resposta_casam_cada_um_com_o_seu():
    c = simular(
        registro("Maria Clara Lins"),
        registro("Maria Alice Lins"),
        registro("Maria Alice Lins", linha=9),
        registro("Maria Clara Lins", linha=9),
    ).cadastros
    assert sorted(x.nome for x in c.criancas) == ["Maria Alice Lins", "Maria Clara Lins"]


def test_irmaos_com_primeiro_nome_igual_e_datas_diferentes_nao_sao_unidos():
    c = simular(
        registro("João Pedro Lins"), registro("João Gabriel Lins", date(2016, 1, 1), linha=3)
    ).cadastros
    assert len(c.criancas) == 2


def test_pai_e_mae_ficam_ligados_a_mesma_crianca():
    c = simular(
        registro(), registro(linha=3, responsavel="Davi Moreira", celular="64911112222")
    ).cadastros
    assert len(c.criancas) == 1
    assert len(c.criancas[0].responsaveis_ids) == 2


def test_celular_invalido_nao_duplica_a_crianca():
    c = simular(
        registro(celular="64 99000001"),
        registro(celular="64 99000001", nascimento=date(2017, 5, 14), linha=3),
    ).cadastros
    assert len(c.criancas) == 1
    assert c.responsaveis[0].celular is None


def test_nome_da_crianca_no_campo_do_responsavel_e_substituido():
    c = simular(registro(responsavel="Bia Moreira"), registro(linha=3)).cadastros
    assert [r.nome for r in c.responsaveis] == ["Clara Moreira"]


def test_restricao_antiga_e_mantida_e_vai_para_conferencia():
    c = simular(registro(ano=2025, restricoes="Amendoim"), registro(restricoes="Não")).cadastros
    assert c.criancas[0].restricoes == "Amendoim"
    assert any("ano anterior" in a for a in c.criancas[0].conferir)


def test_nascimento_de_adulto_nao_e_usado():
    c = simular(registro(nascimento=date(1981, 4, 14))).cadastros
    assert c.criancas[0].nascimento is None
    assert c.inscricoes[0].turma_sugerida_id is None


def test_aba_tratada_encaixa_e_resposta_solta_so_sugere():
    c = simular(
        registro(tratado=True, grupo="B - 3-4", enviado_em=None),
        registro("Caetano Paz", date(2024, 1, 1), celular="64911113333", linha=5),
    ).cadastros
    turmas = {t.id: t.nome for t in c.turmas}
    porstatus = {i.status: i for i in c.inscricoes}
    assert turmas[porstatus[StatusInscricao.ENCAIXADA].turma_id] == "B - 3-4"
    assert turmas[porstatus[StatusInscricao.ENVIADA].turma_sugerida_id] == "A - Bebês"


def test_importar_de_novo_gera_os_mesmos_ids():
    def ids():
        c = simular(registro(ano=2025), registro()).cadastros
        return [x.id for x in (*c.criancas, *c.responsaveis, *c.turmas, *c.inscricoes)]

    assert ids() == ids()


def test_leitura_desfaz_as_trocas_do_excel():
    assert texto_grupo(datetime(2024, 4, 3)) == "3-4"
    assert ler_data("27/07/0024") == date(2024, 7, 27)
    assert ler_data("7/27/0024") == date(2024, 7, 27)


def test_ler_planilha_completa(tmp_path):
    livro = Workbook()
    respostas = livro.active
    respostas.title = "Respostas ao formulário 1"
    respostas.append(
        [
            "Carimbo de data/hora",
            "Nome completo do responsável",
            "Telefone do responsável",
            "Nome completo da criança",
            "Data de nascimento da criança",
            "Informe o tamanho da camiseta",
            "Nome completo da criança 2",
            "Data de nascimento da criança 2",
            "Informe se a criança tem alguma restrição alimentar.",
            "Compartilhe conosco informações importantes",
            "Declaro que li e aceito os termos",
        ]
    )
    quando, nascimento = datetime(2026, 2, 1, 10), datetime(2019, 5, 14)
    respostas.append(
        [quando, "Clara", 64900000001.0, "Bia", nascimento, 8.0, "Sem data", None, "Não", "", "Sim"]
    )
    tratada = livro.create_sheet("Formatado")
    tratada.append(["Cadastro"])
    tratada.append([None, "Nome"])
    tratada.append(["( )", "Bia", nascimento, 6, "Clara", 64900000001.0, "", datetime(2024, 6, 5)])
    grupos = livro.create_sheet("Config")
    grupos.append([0.0, "Bebes"])
    grupos.append([5.0, datetime(2024, 6, 5)])
    caminho = tmp_path / "Inscrições 2026.xlsx"
    livro.save(caminho)

    planilha = ler_planilha(caminho)

    assert planilha.ano == 2026
    assert [g.nome for g in planilha.grupos] == ["Bebes", "5-6"]
    assert [r.tratado for r in planilha.registros] == [False, True]
    assert planilha.registros[0].camiseta == "8"
    assert planilha.registros[0].celular == "64900000001"
    assert "falta de data de nascimento" in planilha.avisos[0]


def test_arquivo_de_exemplo_e_aceito_sem_nada_a_conferir():
    resultado = ImportarPlanilhas().simular([ler_planilha(EXEMPLO)])
    c = resultado.cadastros
    turmas = {t.id: t.nome for t in c.turmas}
    nomes = {x.id: x.nome for x in c.criancas}

    assert resultado.avisos == []
    assert list(turmas.values()) == ["A - Bebês", "B - 3-4", "C - 5-7", "D - 8-10", "E - 11-13"]
    assert {nomes[i.crianca_id]: turmas.get(i.turma_id) for i in c.inscricoes} == {
        "Bia Moreira": "C - 5-7",
        "Theo Moreira": "B - 3-4",
        "Caetano Lins": "D - 8-10",
        "Aurora Paz": None,
    }
    assert len(c.responsaveis) == 3
    assert all(i.termo_aceito and i.camiseta for i in c.inscricoes)
