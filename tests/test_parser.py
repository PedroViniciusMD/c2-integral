import pytest
import sympy as sp

from src.core import parser
from src.core.parser import (
    normalizar_expressao,
    parse_expressao,
    parse_limite,
)

x = sp.Symbol("x")


# Normalização -----------------------------
def test_normalizar_potencia():
    assert normalizar_expressao("xˆ2") == "x^2"


def test_normalizar_raiz():
    assert normalizar_expressao("raiz(x)") == "sqrt(x)"


def test_normalizar_seno():
    assert normalizar_expressao("sen(x)") == "sin(x)"


def test_normalizar_tangente():
    assert normalizar_expressao("tg(x)") == "tan(x)"


def test_normalizar_ln():
    assert normalizar_expressao("ln(x)") == "log(x)"


def test_normalizar_maiusculas():
    assert normalizar_expressao("SEN(X)") == "sin(x)"


def test_normalizar_nome_depois_de_numero():
    assert normalizar_expressao("2sen(x) + 3ln(x)") == "2sin(x) + 3log(x)"


@pytest.mark.parametrize(
    "entrada",
    ["sensor(x)", "seno(x)", "xsen(x)", "tgh(x)", "atg(x)", "lnx", "raizes(x)"],
)
def test_normalizar_nao_troca_trecho_dentro_de_outro_nome(entrada):
    assert normalizar_expressao(entrada) == entrada


def test_normalizar_nao_corrompe_nomes_em_ingles():
    entrada = "sin(x) + tan(x) + log(x) + sqrt(x)"

    assert normalizar_expressao(entrada) == entrada


# Parse -------------------------------------
def test_parse_polinomio():
    resultado = parse_expressao("3x^3 - 5x^2 + x - 7")
    esperado = 3 * x**3 - 5 * x**2 + x - 7

    assert resultado == esperado


def test_parse_fracao():
    resultado = parse_expressao("(x+1)/(x-3)")
    esperado = (x + 1) / (x - 3)

    assert resultado == esperado


def test_parse_raiz():
    resultado = parse_expressao("raiz(x^2 + 4)")
    esperado = sp.sqrt(x**2 + 4)

    assert resultado == esperado


def test_parse_trigonometrica():
    resultado = parse_expressao("2*sen(x) + cos(x)")
    esperado = 2 * sp.sin(x) + sp.cos(x)

    assert resultado == esperado


def test_parse_divisoes():
    resultado = parse_expressao("5/x + x/5")
    esperado = 5 / x + x / 5

    assert resultado == esperado


def test_parse_expoentes_fracionarios():
    resultado = parse_expressao("x^(1/2) + x^(1/3)")
    esperado = x ** sp.Rational(1, 2) + x ** sp.Rational(1, 3)

    assert resultado == esperado


def test_parse_multiplicacao_implicita():
    resultado = parse_expressao("(2x - 1) * (x + 4)")
    esperado = (2 * x - 1) * (x + 4)

    assert resultado == esperado


def test_parse_logaritmos():
    resultado = parse_expressao("log(x) + ln(x^2)")
    esperado = sp.log(x) + sp.log(x**2)

    assert resultado == esperado


def test_parse_funcao_racional():
    resultado = parse_expressao("1/(x^2 - 4)")
    esperado = 1 / (x**2 - 4)

    assert resultado == esperado


def test_parse_raiz_com_multiplicacao_implicita():
    resultado = parse_expressao("raiz(3x + 1) / 2")
    esperado = sp.sqrt(3 * x + 1) / 2

    assert resultado == esperado


def test_parse_produto():
    resultado = parse_expressao("x^2 * (x - 1)")
    esperado = x**2 * (x - 1)

    assert resultado == esperado


def test_parse_fracao_polinomial():
    resultado = parse_expressao("(3x^2 + 2x - 1)/(x+2)")
    esperado = (3 * x**2 + 2 * x - 1) / (x + 2)

    assert resultado == esperado


def test_parse_exponencial():
    resultado = parse_expressao("e^x + e^(-x)")
    esperado = sp.E**x + sp.E ** (-x)

    assert resultado == esperado


def test_parse_tangente():
    resultado = parse_expressao("tg(x)/(1 + x^2)")
    esperado = sp.tan(x) / (1 + x**2)

    assert resultado == esperado


def test_parse_log10():
    resultado = parse_expressao("log10(x)")
    esperado = sp.log(x, 10)

    assert sp.simplify(resultado - esperado) == 0


# Erros -------------------------------------
def test_expressao_vazia():
    with pytest.raises(ValueError):
        parse_expressao("")


def test_expressao_so_com_espacos():
    with pytest.raises(ValueError):
        parse_expressao("   ")


def test_expressao_invalida():
    with pytest.raises(ValueError):
        parse_expressao("x^^2")


def test_parenteses_incompletos():
    with pytest.raises(ValueError):
        parse_expressao("(x + 2")


# Segurança ----------------------------------
entradas_maliciosas = [
    '__import__("os").getcwd()',
    "__import__('os').system('echo invadido')",
    "_",
    "x._",
    '"x"',
    "'x'",
    "[x]",
    "{x}",
    "x; x",
    "lambda: x",
    "lambda",
    "x.subs(x, 1)",
    "(1).real",
    "exit()",
    "eval(x)",
    "open(x)",
    "x == x",
    "x // 2",
    "x % 2",
    "x @ x",
    "x \\ 2",
]


@pytest.mark.parametrize("entrada", entradas_maliciosas)
def test_expressao_rejeita_entrada_que_executaria_codigo(entrada):
    with pytest.raises(ValueError, match="^Expressão matemática inválida."):
        parse_expressao(entrada)


@pytest.mark.parametrize("entrada", entradas_maliciosas)
def test_limite_rejeita_entrada_que_executaria_codigo(entrada):
    with pytest.raises(ValueError, match="^Limite inválido."):
        parse_limite(entrada)


@pytest.mark.parametrize("entrada", entradas_maliciosas)
def test_entrada_maliciosa_nao_chega_ao_parse_expr(entrada, monkeypatch):
    def parse_expr_proibido(*args, **kwargs):
        raise AssertionError("parse_expr não deveria ser chamado")

    monkeypatch.setattr(parser, "parse_expr", parse_expr_proibido)

    with pytest.raises(ValueError):
        parse_expressao(entrada)
    with pytest.raises(ValueError):
        parse_limite(entrada)


def test_mensagem_indica_caractere_proibido():
    with pytest.raises(ValueError) as erro:
        parse_expressao('__import__("os").getcwd()')

    assert str(erro.value) == (
        "Expressão matemática inválida. Caractere não permitido: '_'."
    )


def test_mensagem_indica_nome_nao_reconhecido():
    with pytest.raises(ValueError) as erro:
        parse_expressao("lambda")

    assert str(erro.value) == (
        "Expressão matemática inválida. Nome não reconhecido: lambda."
    )


@pytest.mark.parametrize("entrada", ["sensor(x)", "seno(x)", "tgh(x)", "lnx"])
def test_nome_que_contem_nome_em_portugues_e_rejeitado(entrada):
    with pytest.raises(ValueError, match="Nome não reconhecido"):
        parse_expressao(entrada)


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("2sen(x)", 2 * sp.sin(x)),
        ("sen x", sp.sin(x)),
        ("sen(x)cos(x)", sp.sin(x) * sp.cos(x)),
        ("SEN(X) + TG(X)", sp.sin(x) + sp.tan(x)),
        ("xx", x**2),
        ("xe^x", x * sp.exp(x)),
        ("x2", 2 * x),
        ("1.5x", sp.Rational(3, 2) * x),
        (".5x", x / 2),
        ("2e3", sp.Integer(2000)),
        ("x**2", x**2),
        ("2pi x", 2 * sp.pi * x),
        ("log(x, 2)", sp.log(x, 2)),
        ("\xa0x ˆ 2 ", x**2),
    ],
)
def test_entradas_validas_continuam_aceitas(entrada, esperado):
    assert sp.simplify(parse_expressao(entrada) - esperado) == 0


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("pi/2", sp.pi / 2),
        ("raiz(2)", sp.sqrt(2)),
        ("-1.5", sp.Rational(-3, 2)),
        ("e^2", sp.E**2),
        ("ln(2)", sp.log(2)),
    ],
)
def test_limites_validos_continuam_aceitos(entrada, esperado):
    assert parse_limite(entrada) == esperado


# Infinito ---------------------------------
@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("∞", "oo"),
        ("-∞", "-oo"),
        ("inf", "oo"),
        ("-INF", "-oo"),
        ("oo", "oo"),
        ("- ∞", "- oo"),
    ],
)
def test_normalizar_converte_infinito_para_oo(entrada, esperado):
    assert normalizar_expressao(entrada) == esperado


@pytest.mark.parametrize("entrada", ["infinito", "xinf", "inf2", "sinf"])
def test_normalizar_nao_troca_inf_dentro_de_outro_nome(entrada):
    assert normalizar_expressao(entrada) == entrada


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("oo", sp.oo),
        ("inf", sp.oo),
        ("∞", sp.oo),
        ("-oo", -sp.oo),
        ("-inf", -sp.oo),
        ("-∞", -sp.oo),
        (" - ∞ ", -sp.oo),
        ("INF", sp.oo),
    ],
)
def test_limite_aceita_infinito(entrada, esperado):
    assert parse_limite(entrada) == esperado


def test_simbolo_infinito_passa_pela_validacao_segura_so_depois_de_convertido():
    with pytest.raises(ValueError, match="Caractere não permitido"):
        parser.validar_entrada_segura("∞", "Limite inválido.", aceitar_infinito=True)
    parser.validar_entrada_segura(
        normalizar_expressao("∞"), "Limite inválido.", aceitar_infinito=True
    )


@pytest.mark.parametrize("entrada", ["zoo", "nan", "infinito", "xinf", "oo_"])
def test_limite_rejeita_outros_nomes_de_infinito(entrada):
    with pytest.raises(ValueError, match="Limite inválido"):
        parse_limite(entrada)


@pytest.mark.parametrize("entrada", ["oo", "inf", "∞", "x + oo", "1/inf", "2∞", "-∞*x"])
def test_expressao_rejeita_infinito_com_mensagem_clara(entrada):
    with pytest.raises(ValueError) as erro:
        parse_expressao(entrada)

    assert str(erro.value) == parser.MENSAGEM_INFINITO_NA_EXPRESSAO
    assert "só pode ser usado nos limites" in str(erro.value)


def test_expressao_com_infinito_nao_chega_ao_parse_expr(monkeypatch):
    def parse_expr_proibido(*_argumentos, **_opcoes):
        raise AssertionError("A expressão com infinito chegou ao parse_expr")

    monkeypatch.setattr(parser, "parse_expr", parse_expr_proibido)

    with pytest.raises(ValueError, match="nos limites"):
        parse_expressao("x*∞")
