import pytest
import sympy as sp

from src.ui.exemplos import EXEMPLOS
from src.ui.interface import (
    processar_integral_definida,
    processar_integral_indefinida,
)


@pytest.mark.parametrize("exemplo", EXEMPLOS, ids=lambda exemplo: exemplo.rotulo)
def test_cada_exemplo_e_calculado_sem_erro(exemplo):
    if exemplo.tipo == "definida":
        resultado = processar_integral_definida(
            exemplo.expressao, exemplo.inferior, exemplo.superior
        )
        assert resultado.resultado.is_finite
    else:
        assert exemplo.tipo == "indefinida"
        assert exemplo.inferior == exemplo.superior == ""
        resultado = processar_integral_indefinida(exemplo.expressao)
        assert not resultado.resultado.has(sp.Integral)


def test_exemplos_sao_variados():
    tipos = [exemplo.tipo for exemplo in EXEMPLOS]
    textos = " ".join(
        f"{exemplo.expressao} {exemplo.inferior} {exemplo.superior}"
        for exemplo in EXEMPLOS
    )

    assert 6 <= len(EXEMPLOS) <= 10
    assert len({exemplo.rotulo for exemplo in EXEMPLOS}) == len(EXEMPLOS)
    assert set(tipos) == {"indefinida", "definida"}
    assert tipos == sorted(tipos, key=["indefinida", "definida"].index)
    for trecho in ("sen(", "ln(", "raiz(", "^", "pi"):
        assert trecho in textos


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        ("1/x^2", "1", "∞", sp.Integer(1)),
        ("e^(-x^2)", "-∞", "∞", sp.sqrt(sp.pi)),
    ],
)
def test_exemplos_de_integrais_improprias(expressao, inferior, superior, esperado):
    exemplo = next(
        exemplo
        for exemplo in EXEMPLOS
        if (exemplo.expressao, exemplo.inferior, exemplo.superior)
        == (expressao, inferior, superior)
    )
    resultado = processar_integral_definida(
        exemplo.expressao, exemplo.inferior, exemplo.superior
    )

    assert exemplo.tipo == "definida"
    assert "∞" in exemplo.rotulo
    assert resultado.resultado == esperado
    assert not resultado.numerico
