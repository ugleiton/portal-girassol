from datetime import date

import pytest

from portal.dominio.encaixe import propor_encaixe
from portal.dominio.entidades import Turma
from portal.dominio.erros import RegraViolada

CORTE = date(2027, 3, 1)


def turma(id, minima, maxima, vagas=None):
    return Turma(id, "p", id, f"{minima}-{maxima}", minima, maxima, vagas)


def test_respeita_vagas_na_ordem_de_envio():
    turmas = [turma("D", 7, 8, vagas=2)]
    crianca = date(2019, 5, 14)
    propostas = propor_encaixe([("1", crianca), ("2", crianca)], turmas, {"D": 1}, CORTE)
    assert [p.turma_id for p in propostas] == ["D", None]
    assert propostas[1].motivo == "Turma lotada"


def test_distribui_entre_turmas_da_mesma_idade():
    turmas = [turma("D1", 7, 8), turma("D2", 7, 8)]
    pendentes = [(str(i), date(2019, 5, 14)) for i in range(4)]
    propostas = propor_encaixe(pendentes, turmas, {}, CORTE)
    assert sorted(p.turma_id for p in propostas) == ["D1", "D1", "D2", "D2"]


def test_explica_por_que_nao_encaixou():
    propostas = propor_encaixe(
        [("1", None), ("2", date(2010, 1, 1))], [turma("D", 7, 8)], {}, CORTE
    )
    assert [p.motivo for p in propostas] == [
        "Conferir a data de nascimento",
        "Nenhuma turma para 17 anos",
    ]


def test_turma_com_faixa_invertida_e_recusada():
    with pytest.raises(RegraViolada):
        turma("D", 8, 7)
