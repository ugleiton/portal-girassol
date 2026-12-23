from datetime import date

import pytest

from portal.dominio.encaixe import idade_em
from portal.dominio.valores import ler_camiseta, ler_celulares, resposta_negativa


@pytest.mark.parametrize(
    ("texto", "numeros"),
    [
        ("(64) 9 0000-0001", ("64900000001",)),
        ("064-900000001", ("64900000001",)),
        ("+55 64 90000-0001", ("64900000001",)),
        ("90000-0001", ("64900000001",)),
        ("64 90000-0001 whats", ("64900000001",)),
        ("64900000001 ou 64900000002", ("64900000001", "64900000002")),
        ("64 99000001", ()),
        ("", ()),
    ],
)
def test_ler_celulares(texto, numeros):
    assert ler_celulares(texto).numeros == numeros


@pytest.mark.parametrize(
    ("texto", "tamanho"),
    [
        ("12", "12 anos"),
        ("Tamanho 12 anos", "12 anos"),
        ("3anos", "3 anos"),
        ("09 anos", "9 anos"),
        ("1 ano", "1 ano"),
        ("P adulto", "P"),
        ("8/10", None),
        ("Body 9 meses", None),
    ],
)
def test_ler_camiseta(texto, tamanho):
    assert ler_camiseta(texto) == tamanho


@pytest.mark.parametrize("texto", ["Não", "nao tem ", "Sem restrição", "Nenhuma!", "", None])
def test_resposta_negativa(texto):
    assert resposta_negativa(texto)


@pytest.mark.parametrize("texto", ["Não come doces", "Intolerância a lactose", "Sem lactose"])
def test_restricao_escrita_com_negacao_nao_se_perde(texto):
    assert not resposta_negativa(texto)


def test_idade_na_data_de_corte():
    corte = date(2027, 3, 1)
    assert idade_em(date(2020, 3, 1), corte) == 7
    assert idade_em(date(2020, 3, 2), corte) == 6
    assert idade_em(date(2027, 5, 1), corte) == 0
