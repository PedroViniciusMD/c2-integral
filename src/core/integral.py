from itertools import pairwise

import mpmath
import sympy as sp
from sympy.calculus.util import singularities

PRECISOES_NUMERICAS = (30, 45)
"""Dígitos de trabalho do mpmath nas duas passadas da integração numérica."""

TOLERANCIA_NUMERICA = sp.Float("1e-10")
"""Erro relativo máximo aceito na estimativa da integração numérica."""


MENSAGEM_DIVERGENTE = "A integral diverge."
MENSAGEM_INVALIDA = "A integral é divergente ou tem resultado inválido."


class IntegralNaoResolvida(ValueError):
    """O cálculo simbólico não encontrou a integral definida."""

    def __init__(self):
        super().__init__("Integral não resolvida pelo cálculo simbólico.")


# Indefinida
def calcular_integral_indefinida(expressao):
    x = sp.Symbol("x")
    resultado = sp.integrate(expressao, x)
    return resultado


def _pontos_de_divisao(expressao, inferior, superior):
    """Extremos e singularidades de ``[inferior, superior]``, em ordem.

    Os extremos podem ser ``-oo`` e ``oo``; ``Interval`` os trata como abertos.
    De ``-oo`` a ``oo`` o intervalo também é dividido em 0, como na definição
    da integral imprópria: cada metade precisa convergir sozinha, e ``x`` de
    ``-oo`` a ``oo`` diverge em vez de virar ``oo - oo``.
    """
    x = sp.Symbol("x")
    pontos = singularities(expressao, x).intersect(sp.Interval(inferior, superior))
    if not pontos.is_FiniteSet:
        raise ValueError("Não foi possível verificar a convergência da integral.")
    if inferior == -sp.oo and superior == sp.oo:
        pontos = pontos | {sp.Integer(0)}
    return [inferior, *sorted(pontos - {inferior, superior}), superior]


def _verificar_trecho(trecho):
    """Rejeita o resultado de um trecho que não é um número real finito.

    ``oo``/``-oo`` e ``AccumBounds`` (oscilação sem limite, como ``sen(x)`` de
    0 a oo) indicam divergência; ``nan``, ``zoo`` e complexos são inválidos.
    """
    if trecho.has(sp.oo, -sp.oo, sp.AccumBounds):
        raise ValueError(MENSAGEM_DIVERGENTE)
    if trecho.has(sp.nan, sp.zoo) or trecho.is_real is False:
        raise ValueError(MENSAGEM_INVALIDA)
    if trecho.is_finite is False:
        raise ValueError(MENSAGEM_DIVERGENTE)


# Definida
def calcular_integral_definida(expressao, limite_inferior, limite_superior):
    """Calcula uma integral definida de objetos SymPy em relação a x.

    Os limites podem ser infinitos (integral imprópria). Lança
    ``IntegralNaoResolvida`` quando o SymPy não encontra o resultado e
    ``ValueError`` com ``MENSAGEM_DIVERGENTE`` quando a integral diverge.
    """
    x = sp.Symbol("x")
    if limite_inferior == limite_superior:
        return sp.Integer(0)

    inferior, superior = sorted((limite_inferior, limite_superior))
    limites = _pontos_de_divisao(expressao, inferior, superior)
    resultado = sp.Integer(0)
    for inicio, fim in pairwise(limites):
        trecho = sp.integrate(expressao, (x, inicio, fim))
        if trecho.has(sp.Integral):
            raise IntegralNaoResolvida()
        _verificar_trecho(trecho)
        resultado += trecho

    if resultado.has(sp.Integral):
        raise IntegralNaoResolvida()
    _verificar_trecho(resultado)
    return resultado if limite_inferior == inferior else -resultado


def _ponto_mpmath(ponto, digitos):
    if ponto == sp.oo:
        return mpmath.inf
    if ponto == -sp.oo:
        return -mpmath.inf
    return mpmath.mpf(str(sp.N(ponto, digitos)))


def _quadratura(expressao, limites, digitos):
    """Uma passada de ``mpmath.quad``; devolve ``(valor, erro)`` em SymPy.

    Limites ``oo`` e ``-oo`` viram ``mpmath.inf``, que o ``quad`` aceita.
    """
    x = sp.Symbol("x")
    with mpmath.workdps(digitos):
        funcao = sp.lambdify(x, expressao, modules="mpmath")
        pontos = [_ponto_mpmath(ponto, digitos) for ponto in limites]
        valor, erro = mpmath.quad(funcao, pontos, error=True)
        return sp.sympify(valor), sp.sympify(erro)


def calcular_integral_definida_numerica(expressao, limite_inferior, limite_superior):
    """Aproxima a integral definida com ``mpmath.quad`` (tanh-sinh).

    Aceita limites infinitos (integral imprópria). O intervalo é dividido nas
    singularidades, como no cálculo simbólico, e a quadratura roda com as
    duas precisões de ``PRECISOES_NUMERICAS``. Se a estimativa de erro ou a
    diferença entre as passadas passar da ``TOLERANCIA_NUMERICA`` relativa, a
    integral é tratada como divergente ou sem convergência e nenhum número é
    devolvido.
    """
    if limite_inferior == limite_superior:
        return sp.Float(0)

    inferior, superior = sorted((limite_inferior, limite_superior))
    limites = _pontos_de_divisao(expressao, inferior, superior)
    falha = "A integração numérica falhou para esta expressão."
    try:
        passadas = [
            _quadratura(expressao, limites, digitos) for digitos in PRECISOES_NUMERICAS
        ]
    except Exception as excecao:  # noqa: BLE001 - qualquer falha vira mensagem
        raise ValueError(falha) from excecao

    for valor, erro in passadas:
        if not valor.is_number or valor.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
            raise ValueError(falha)
    (anterior, _), (valor, erro) = passadas
    real, imaginario = valor.as_real_imag()
    limite_erro = TOLERANCIA_NUMERICA * max(sp.Integer(1), abs(real))
    if not erro.is_finite or erro > limite_erro or abs(valor - anterior) > limite_erro:
        raise ValueError(
            "A integração numérica não convergiu: a integral pode ser divergente."
        )
    if abs(imaginario) > limite_erro:
        raise ValueError(MENSAGEM_INVALIDA)
    if abs(real) <= erro:
        real = sp.Integer(0)
    resultado = sp.Float(real, 15)
    return resultado if limite_inferior == inferior else -resultado
