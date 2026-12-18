import pytest
import sympy as sp

from src.core.validation import (
    limite_infinito,
    validar_dominio_real,
    validar_limite,
    validar_ponto_comum,
)

X = sp.Symbol("x")


@pytest.mark.parametrize(
    "limite", [sp.Integer(0), sp.Rational(-1, 2), sp.pi, sp.sqrt(2), sp.oo, -sp.oo]
)
def test_aceita_reais_finitos_e_infinitos_com_sinal(limite):
    validar_limite(limite)


@pytest.mark.parametrize(
    "limite",
    [sp.zoo, sp.nan, sp.I, 1 + sp.I, sp.I * sp.oo, sp.oo - sp.oo],
)
def test_rejeita_zoo_nan_e_complexos(limite):
    with pytest.raises(ValueError, match="real"):
        validar_limite(limite)


def test_rejeita_limite_com_variavel():
    with pytest.raises(ValueError, match="variáveis"):
        validar_limite(X + sp.oo)


def test_rejeita_limite_que_nao_e_sympy():
    with pytest.raises(TypeError):
        validar_limite(float("inf"))


def test_identifica_limites_infinitos():
    assert limite_infinito(sp.oo)
    assert limite_infinito(-sp.oo)
    assert not limite_infinito(sp.zoo)
    assert not limite_infinito(sp.Integer(10) ** 100)


@pytest.mark.parametrize("infinito", [sp.oo, -sp.oo])
def test_mesmo_infinito_nos_dois_limites_e_rejeitado(infinito):
    with pytest.raises(ValueError, match="mesmo infinito"):
        validar_ponto_comum(1 / X**2, infinito, infinito)


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior"),
    [
        (sp.sqrt(X), -sp.oo, sp.Integer(0)),
        (sp.log(X), -sp.oo, sp.Integer(-1)),
        (sp.sqrt(X), sp.Integer(1), -sp.oo),
        (sp.sqrt(-X), sp.Integer(1), sp.oo),
    ],
)
def test_dominio_real_rejeita_trecho_complexo_ilimitado(expressao, inferior, superior):
    with pytest.raises(ValueError, match="domínio real"):
        validar_dominio_real(expressao, inferior, superior)


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior"),
    [
        (1 / X**2, sp.Integer(1), sp.oo),
        (sp.exp(-(X**2)), -sp.oo, sp.oo),
        (sp.sqrt(X), sp.oo, sp.Integer(0)),
        (sp.exp(X), -sp.oo, sp.Integer(0)),
    ],
)
def test_dominio_real_aceita_intervalo_ilimitado_real(expressao, inferior, superior):
    validar_dominio_real(expressao, inferior, superior)
