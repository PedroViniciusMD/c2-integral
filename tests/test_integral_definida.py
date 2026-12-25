import re

import pytest
import sympy as sp

from src.core import integral
from src.core.integral import IntegralNaoResolvida
from src.core.integral import calcular_integral_definida as integrar
from src.core.integral import calcular_integral_definida_numerica as integrar_numerica
from src.ui.interface import calcular_integral_definida, processar_integral_definida

X = sp.Symbol("x")


def test_calculo_recebe_objetos_sympy():
    resultado = integrar(sp.Symbol("x") ** 2, sp.Integer(0), sp.Integer(2))

    assert sp.simplify(resultado - sp.Rational(8, 3)) == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        ("x^2", "0", "2", sp.Rational(8, 3)),
        ("x", "-2", "1", sp.Rational(-3, 2)),
        ("x", "0", "1/2", sp.Rational(1, 8)),
        ("x", "0", "pi", sp.pi**2 / 2),
        ("x", "0", "e", sp.E**2 / 2),
        ("x", "0", "raiz(2)", sp.Integer(1)),
        ("pi*x", "0", "1", sp.pi / 2),
        ("x", "0", "0.5", sp.Rational(1, 8)),
        ("0.5x", "0", "1", sp.Rational(1, 4)),
        ("x^2", "2", "0", sp.Rational(-8, 3)),
        ("x^2", "2", "2", sp.Integer(0)),
    ],
)
def test_calcular_integral_definida_regular(expressao, inferior, superior, esperado):
    resultado = calcular_integral_definida(expressao, inferior, superior)

    assert isinstance(resultado, sp.Basic)
    assert not resultado.has(sp.Float)
    assert sp.simplify(resultado - esperado) == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "mensagem"),
    [
        ("", "0", "1", "expressão"),
        ("x^^2", "0", "1", "expressão"),
        ("y", "0", "1", "variável x"),
        ("x", "", "1", "limite"),
        ("x", "0", "1+", "limite"),
        ("x", "x", "1", "variáveis"),
        ("x", "0", "y", "variáveis"),
        ("x", "0", "raiz(-1)", "real"),
        ("x", "0", "1/0", "real ou ±∞"),
    ],
)
def test_rejeitar_entrada_invalida(expressao, inferior, superior, mensagem):
    with pytest.raises((ValueError, TypeError), match=f"(?i){re.escape(mensagem)}"):
        calcular_integral_definida(expressao, inferior, superior)


def test_singularidade_convergente():
    resultado = calcular_integral_definida("1/raiz(x)", "0", "1")

    assert sp.simplify(resultado - sp.Integer(2)) == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        ("1/raiz(1-x)", "0", "1", sp.Integer(2)),
        ("1/raiz(raiz(x^2))", "-1", "1", sp.Integer(4)),
        ("1/raiz(x)", "1", "0", sp.Integer(-2)),
    ],
)
def test_singularidades_convergentes_em_outros_intervalos(
    expressao, inferior, superior, esperado
):
    resultado = calcular_integral_definida(expressao, inferior, superior)

    assert isinstance(resultado, sp.Basic)
    assert not resultado.has(sp.Float)
    assert sp.simplify(resultado - esperado) == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior"),
    [
        ("1/x", "-1", "1"),
        ("1/x", "0", "0"),
        ("1/x", "0", "1"),
        ("1/x", "1", "-1"),
    ],
)
def test_rejeitar_singularidade_divergente(expressao, inferior, superior):
    with pytest.raises(ValueError, match="(?i)singular|diverge"):
        calcular_integral_definida(expressao, inferior, superior)


def test_rejeitar_cancelamento_entre_trechos_divergentes():
    # Cada lado de x=1 diverge, apesar de o valor principal ser zero.
    with pytest.raises(ValueError, match="A integral diverge."):
        calcular_integral_definida("1/(x-1)", "0", "2")


def test_limites_iguais_em_ponto_regular_continuam_zero():
    assert calcular_integral_definida("1/x", "1", "1") == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior"),
    [
        ("raiz(x)", "-1", "1"),
        ("raiz(x)", "1", "-1"),
        ("raiz((x-1)*(x-2))", "0", "3"),
        ("raiz(-1)*x", "-1", "1"),
        ("raiz(-1)*(x+1)*(x+1/2)*x*(x-1/2)*(x-1)", "-1", "1"),
    ],
)
def test_rejeitar_trecho_comprovadamente_fora_do_dominio_real(
    expressao, inferior, superior
):
    with pytest.raises(ValueError, match="(?i)domínio real"):
        calcular_integral_definida(expressao, inferior, superior)


def test_raiz_em_intervalo_real_continua_exata():
    resultado = calcular_integral_definida("raiz(x)", "0", "1")

    assert sp.simplify(resultado - sp.Rational(2, 3)) == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        ("ln(x)", "0", "1", sp.Integer(-1)),
        ("ln(1-x)", "0", "1", sp.Integer(-1)),
        ("ln(x)", "1", "0", sp.Integer(1)),
        ("ln(x^2)", "-1", "1", sp.Integer(-4)),
    ],
)
def test_singularidade_logaritmica_convergente(expressao, inferior, superior, esperado):
    resultado = calcular_integral_definida(expressao, inferior, superior)

    assert isinstance(resultado, sp.Basic)
    assert sp.simplify(resultado - esperado) == 0


def test_aceitar_resultado_calculado_com_propriedades_inconclusivas():
    resultado = calcular_integral_definida("e^(x^2)", "0", "1")

    assert resultado.is_real is None or resultado.is_finite is None
    assert sp.simplify(resultado - sp.sqrt(sp.pi) * sp.erfi(1) / 2) == 0


def test_calculo_simbolico_sinaliza_integral_nao_resolvida():
    x = sp.Symbol("x")

    with pytest.raises(IntegralNaoResolvida, match="(?i)não resolvida"):
        integrar(sp.exp(x**x), sp.Integer(0), sp.Integer(1))


def test_integral_nao_resolvida_e_valueerror():
    assert issubclass(IntegralNaoResolvida, ValueError)


def test_calculo_simbolico_sinaliza_integral_nao_resolvida_aninhada(monkeypatch):
    x = sp.Symbol("x")
    pendente = sp.Integral(sp.exp(x**x), (x, 0, 1))
    monkeypatch.setattr(sp, "integrate", lambda *args: sp.Integer(1) + pendente)

    with pytest.raises(IntegralNaoResolvida):
        integrar(x, sp.Integer(0), sp.Integer(1))


def test_entrada_textual_sem_solucao_simbolica_usa_valor_numerico():
    resultado = processar_integral_definida("e^(x^x)", "0", "1")

    assert resultado.numerico
    assert isinstance(resultado.resultado, sp.Float)
    assert abs(resultado.resultado - sp.Float("2.19754")) < sp.Float("1e-5")


def test_resultado_simbolico_nao_e_marcado_como_numerico():
    resultado = processar_integral_definida("x^2", "0", "2")

    assert not resultado.numerico
    assert resultado.resultado == sp.Rational(8, 3)


# Integração numérica


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        (sp.exp(X**2), 0, 1, "1.46265174590718"),
        (X**X, 0, 1, "0.783430510712134"),
        (sp.sin(sp.sin(X)), 0, 3, "1.77649660350838"),
        (sp.exp(sp.sin(X)), 0, 10, "14.6039909774748"),
        (X**2, 0, 2, "2.66666666666667"),
    ],
)
def test_integracao_numerica_aproxima_o_valor(expressao, inferior, superior, esperado):
    resultado = integrar_numerica(expressao, sp.Integer(inferior), sp.Integer(superior))

    assert isinstance(resultado, sp.Float)
    assert abs(resultado - sp.Float(esperado)) < sp.Float("1e-12")


def test_integracao_numerica_de_e_elevado_a_x_ao_quadrado():
    resultado = integrar_numerica(sp.exp(X**2), sp.Integer(0), sp.Integer(1))

    assert round(float(resultado), 4) == 1.4627


def test_integracao_numerica_respeita_a_ordem_dos_limites():
    resultado = integrar_numerica(X**X, sp.Integer(1), sp.Integer(0))

    assert abs(resultado + sp.Float("0.783430510712134")) < sp.Float("1e-12")


def test_integracao_numerica_com_limites_iguais_e_zero():
    assert integrar_numerica(X**X, sp.Integer(1), sp.Integer(1)).is_zero


def test_integracao_numerica_divide_nas_singularidades():
    expressao = sp.exp(sp.sin(X)) * sp.log(X**2)

    resultado = integrar_numerica(expressao, sp.Integer(-1), sp.Integer(1))

    assert abs(resultado - sp.Float("-4.20212149262382")) < sp.Float("1e-12")


def test_integracao_numerica_zera_resultado_dentro_do_erro():
    resultado = integrar_numerica(
        sp.sin(X) * sp.exp(X**2), sp.Integer(-1), sp.Integer(1)
    )

    assert resultado.is_zero


@pytest.mark.parametrize(
    "expressao",
    [X**X / sp.sin(X), sp.exp(X**2) / X, sp.exp(sp.sin(X)) / X**2, 1 / X**3],
)
def test_integracao_numerica_rejeita_integral_divergente(expressao):
    with pytest.raises(ValueError, match="(?i)divergente"):
        integrar_numerica(expressao, sp.Integer(0), sp.Integer(1))


def test_integracao_numerica_falha_com_mensagem_clara(monkeypatch):
    def falhar(*_argumentos, **_opcoes):
        raise ZeroDivisionError

    monkeypatch.setattr(integral.mpmath, "quad", falhar)

    with pytest.raises(ValueError, match="(?i)integração numérica falhou"):
        integrar_numerica(X**X, sp.Integer(0), sp.Integer(1))


def test_integracao_numerica_sem_convergencia_nao_devolve_numero(monkeypatch):
    monkeypatch.setattr(
        integral.mpmath,
        "quad",
        lambda *_argumentos, **_opcoes: (
            integral.mpmath.mpf(3),
            integral.mpmath.mpf(1),
        ),
    )

    with pytest.raises(ValueError, match="(?i)não convergiu"):
        integrar_numerica(X**X, sp.Integer(0), sp.Integer(1))


def test_integracao_numerica_rejeita_passadas_diferentes(monkeypatch):
    valores = iter([integral.mpmath.mpf(1), integral.mpmath.mpf(2)])
    monkeypatch.setattr(
        integral.mpmath,
        "quad",
        lambda *_argumentos, **_opcoes: (next(valores), integral.mpmath.mpf(0)),
    )

    with pytest.raises(ValueError, match="(?i)não convergiu"):
        integrar_numerica(X**X, sp.Integer(0), sp.Integer(1))


def test_integracao_numerica_oscilante_sem_convergencia_e_rejeitada():
    with pytest.raises(ValueError, match="(?i)não convergiu"):
        integrar_numerica(sp.sin(1 / X), sp.Integer(0), sp.Integer(1))


def test_integracao_numerica_rejeita_resultado_complexo(monkeypatch):
    monkeypatch.setattr(
        integral.mpmath,
        "quad",
        lambda *_argumentos, **_opcoes: (integral.mpmath.mpc(1, 1), 0),
    )

    with pytest.raises(ValueError, match="(?i)inválido"):
        integrar_numerica(X**X, sp.Integer(0), sp.Integer(1))


@pytest.mark.parametrize("valor", ["nan", "inf"])
def test_integracao_numerica_rejeita_valor_nao_finito(monkeypatch, valor):
    monkeypatch.setattr(
        integral.mpmath,
        "quad",
        lambda *_argumentos, **_opcoes: (integral.mpmath.mpf(valor), 0),
    )

    with pytest.raises(ValueError, match="(?i)falhou"):
        integrar_numerica(X**X, sp.Integer(0), sp.Integer(1))


def test_entrada_divergente_sem_solucao_simbolica_continua_rejeitada():
    with pytest.raises(ValueError, match="(?i)divergente"):
        calcular_integral_definida("x^x/sen(x)", "0", "1")


# Limites infinitos -------------------------
@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        ("1/x^2", "1", "∞", sp.Integer(1)),
        ("1/x^2", "1", "oo", sp.Integer(1)),
        ("e^(-x^2)", "-∞", "∞", sp.sqrt(sp.pi)),
        ("e^(-x^2)", "-inf", "inf", sp.sqrt(sp.pi)),
        ("1/(1+x^2)", "-oo", "oo", sp.pi),
        ("e^x", "-∞", "0", sp.Integer(1)),
        ("e^(-x)", "0", "∞", sp.Integer(1)),
        ("sen(x)/x", "0", "∞", sp.pi / 2),
        ("1/x^2", "-∞", "-1", sp.Integer(1)),
    ],
)
def test_integral_impropria_convergente(expressao, inferior, superior, esperado):
    resultado = processar_integral_definida(expressao, inferior, superior)

    assert not resultado.numerico
    assert sp.simplify(resultado.resultado - esperado) == 0


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "esperado"),
    [
        ("1/x^2", "∞", "1", sp.Integer(-1)),
        ("e^(-x^2)", "∞", "-∞", -sp.sqrt(sp.pi)),
        ("e^x", "0", "-inf", sp.Integer(-1)),
    ],
)
def test_integral_impropria_com_limites_invertidos_troca_o_sinal(
    expressao, inferior, superior, esperado
):
    resultado = processar_integral_definida(expressao, inferior, superior)

    assert sp.simplify(resultado.resultado - esperado) == 0
    assert resultado.limite_inferior > resultado.limite_superior


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior"),
    [
        ("1/x", "1", "∞"),
        ("1/raiz(x)", "1", "oo"),
        ("x", "0", "∞"),
        ("e^x", "0", "∞"),
        ("x", "-∞", "∞"),
        ("x^3", "-inf", "inf"),
        ("1/x", "-∞", "∞"),
        ("sen(x)", "0", "∞"),
        ("cos(x)", "-∞", "0"),
        ("1/x", "∞", "1"),
    ],
)
def test_integral_impropria_divergente_tem_mensagem_propria(
    expressao, inferior, superior
):
    with pytest.raises(ValueError) as erro:
        processar_integral_definida(expressao, inferior, superior)

    assert str(erro.value) == integral.MENSAGEM_DIVERGENTE == "A integral diverge."


def test_oscilacao_sem_limite_nao_vira_numero():
    # O SymPy devolve AccumBounds(0, 2), que é "finito" mas não é um valor.
    with pytest.raises(ValueError, match="A integral diverge."):
        integrar(sp.sin(X), sp.Integer(0), sp.oo)


def test_de_menos_a_mais_infinito_divide_em_zero():
    assert integral._pontos_de_divisao(X, -sp.oo, sp.oo) == [-sp.oo, 0, sp.oo]
    assert integral._pontos_de_divisao(1 / X, -sp.oo, sp.oo) == [-sp.oo, 0, sp.oo]
    assert integral._pontos_de_divisao(1 / (X - 1), -sp.oo, sp.oo) == [
        -sp.oo,
        0,
        1,
        sp.oo,
    ]


def test_integral_impropria_sem_solucao_simbolica_usa_quad_com_infinito(monkeypatch):
    chamadas = []
    quad_original = integral.mpmath.quad

    def quad_registrado(funcao, pontos, **opcoes):
        chamadas.append(list(pontos))
        return quad_original(funcao, pontos, **opcoes)

    monkeypatch.setattr(integral.mpmath, "quad", quad_registrado)

    resultado = processar_integral_definida("x^(-x)", "1", "∞")

    assert resultado.numerico
    assert abs(resultado.resultado - sp.Float("0.704169960437474")) < 1e-12
    assert chamadas
    assert all(pontos[-1] == integral.mpmath.inf for pontos in chamadas)


def test_integral_impropria_numerica_com_limites_invertidos():
    resultado = processar_integral_definida("x^(-x)", "∞", "1")

    assert resultado.numerico
    assert abs(resultado.resultado + sp.Float("0.704169960437474")) < 1e-12


def test_integral_impropria_numerica_dos_dois_lados():
    resultado = integrar_numerica(sp.exp(-(X**2)), -sp.oo, sp.oo)

    assert abs(resultado - sp.sqrt(sp.pi).evalf(15)) < 1e-12


def test_integral_impropria_numerica_divergente_e_rejeitada():
    with pytest.raises(ValueError, match="(?i)não convergiu"):
        processar_integral_definida("x^x", "1", "∞")


@pytest.mark.parametrize("infinito", ["∞", "-∞"])
def test_mesmo_infinito_nos_dois_limites_e_rejeitado(infinito):
    with pytest.raises(ValueError, match="mesmo infinito"):
        processar_integral_definida("1/x^2", infinito, infinito)


@pytest.mark.parametrize(
    ("inferior", "superior", "campo"),
    [("1/0", "1", "limite_inferior"), ("0", "oo-oo", "limite_superior")],
)
def test_infinito_sem_sinal_ou_indeterminado_e_rejeitado_no_campo(
    inferior, superior, campo
):
    with pytest.raises(ValueError, match="real ou ±∞") as erro:
        processar_integral_definida("x", inferior, superior)

    assert erro.value.campo_entrada == campo


def test_infinito_na_expressao_aponta_o_campo_expressao():
    with pytest.raises(ValueError, match="só pode ser usado nos limites") as erro:
        processar_integral_definida("e^(-x)*oo", "0", "∞")

    assert erro.value.campo_entrada == "expressao"
