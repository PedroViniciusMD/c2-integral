import pytest
import sympy as sp
from matplotlib.mathtext import MathTextParser

from src.core.passos import MENSAGEM_INDISPONIVEL, Passo
from src.ui.interface import (
    ResultadoIntegral,
    processar_integral_definida,
    processar_integral_indefinida,
)
from src.ui.tarefas import (
    AVISO_NUMERICO,
    aviso_resultado,
    formatar_aproximado,
    mathtext_aproximado,
    mathtext_resultado,
    passos_tarefa,
    preparar_grafico_tarefa,
    texto_para_copia,
    valor_aproximado,
)

x = sp.Symbol("x")


def definida(resultado, numerico=False):
    return ResultadoIntegral(x, resultado, sp.Integer(0), sp.Integer(1), numerico)


@pytest.mark.parametrize(
    ("valor", "texto", "formula"),
    [
        (sp.Rational(8, 3), "2,6667", "2{,}6667"),
        (sp.Rational(-8, 3), "-2,6667", "-2{,}6667"),
        (sp.Rational(1, 2), "0,5", "0{,}5"),
        (sp.pi * 1000, "3141,6", "3141{,}6"),
        (sp.Rational(1, 3000), "0,00033333", "0{,}00033333"),
        (sp.Float("99999.4"), "99999", "99999"),
        (sp.Float("123456.7"), "1,2346e5", r"1{,}2346 \times 10^{5}"),
        (sp.Float("999996"), "1e6", r"1 \times 10^{6}"),
        (sp.Float("1e-9"), "1e-9", r"1 \times 10^{-9}"),
        (sp.Float("-0.000012345678"), "-1,2346e-5", r"-1{,}2346 \times 10^{-5}"),
        (sp.Float("1e400"), "1e400", r"1 \times 10^{400}"),
        (sp.Integer(0), "0", "0"),
    ],
)
def test_formata_com_cinco_algarismos_significativos(valor, texto, formula):
    assert formatar_aproximado(valor) == texto
    assert mathtext_aproximado(valor) == formula
    MathTextParser("agg").parse(f"${formula}$")


@pytest.mark.parametrize(
    ("resultado", "texto", "formula"),
    [
        (sp.Rational(8, 3), "8/3 ≈ 2,6667", r"$\frac{8}{3} \approx 2{,}6667$"),
        (sp.pi, "pi ≈ 3,1416", r"$\pi \approx 3{,}1416$"),
        (sp.log(2), "log(2) ≈ 0,69315", r"$\log{\left(2 \right)} \approx 0{,}69315$"),
        (sp.Integer(2), "2", "$2$"),
        (sp.Integer(-3), "-3", "$-3$"),
        (sp.Integer(0), "0", "$0$"),
        (sp.Float("2.5"), "2.50000000000000", "$2.5$"),
    ],
)
def test_definida_exata_mostra_aproximacao_so_quando_acrescenta(
    resultado, texto, formula
):
    item = definida(resultado)

    assert texto_para_copia(item) == texto
    assert mathtext_resultado(item) == formula
    assert aviso_resultado(item) is None
    MathTextParser("agg").parse(formula)


def test_inteiro_e_decimal_nao_tem_valor_aproximado():
    assert valor_aproximado(definida(sp.Integer(4))) is None
    assert valor_aproximado(definida(sp.Float("0.25"))) is None


def test_indefinida_nao_ganha_valor_aproximado():
    item = ResultadoIntegral(x**2, x**3 / 3)

    assert valor_aproximado(item) is None
    assert texto_para_copia(item) == "x**3/3 + C"
    assert mathtext_resultado(item) == r"$\frac{x^{3}}{3} + C$"
    assert aviso_resultado(item) is None


def test_resultado_numerico_mostra_so_o_valor_aproximado_e_o_aviso():
    item = definida(sp.Float("1.46265174590718"), numerico=True)

    assert texto_para_copia(item) == "≈ 1,4627"
    assert mathtext_resultado(item) == r"$\approx 1{,}4627$"
    assert aviso_resultado(item) == AVISO_NUMERICO
    assert "aproximado" in AVISO_NUMERICO


def test_resultado_numerico_inteiro_continua_marcado_como_aproximado():
    item = definida(sp.Float(0), numerico=True)

    assert texto_para_copia(item) == "≈ 0"
    assert mathtext_resultado(item) == r"$\approx 0$"


def test_resultado_numerico_exige_limites():
    with pytest.raises(ValueError, match="(?i)definida"):
        ResultadoIntegral(x, sp.Float(1), numerico=True)


def test_exemplo_de_e_elevado_a_x_ao_quadrado():
    item = processar_integral_definida("e^(x^2)", "0", "1")

    assert texto_para_copia(item) == "sqrt(pi)*erfi(1)/2 ≈ 1,4627"


def test_sem_solucao_simbolica_formata_o_valor_numerico():
    item = processar_integral_definida("e^(x^x)", "0", "1")

    assert item.numerico
    assert texto_para_copia(item) == "≈ 2,1975"


def test_tarefa_do_grafico_indefinido_prepara_f_e_primitiva():
    resultado = processar_integral_indefinida("sen(x)")

    dados = preparar_grafico_tarefa(resultado, "indefinida", "-pi", "pi")

    assert len(dados.trechos) == 1
    assert len(dados.trechos_primitiva) == 1
    assert (dados.esquerda, dados.direita) == (float(-sp.pi), float(sp.pi))


def test_tarefa_do_grafico_definido_prepara_so_f():
    resultado = processar_integral_definida("x^2", "0", "2")

    dados = preparar_grafico_tarefa(resultado, "definida", "", "")

    assert len(dados.trechos) == 1
    assert dados.trechos_primitiva == ()


def test_passos_da_indefinida_terminam_com_mais_c():
    passos = passos_tarefa(processar_integral_indefinida("x*e^x"))

    assert passos[0].descricao.startswith("Integração por partes")
    assert passos[-1].texto.endswith("+ C")


def test_passos_da_definida_terminam_no_resultado_calculado():
    passos = passos_tarefa(processar_integral_definida("x^2", "0", "2"))

    assert passos[-1].descricao.startswith("Teorema Fundamental do Cálculo")
    assert passos[-1].texto.endswith("= (8/3) - (0) = 8/3")


def test_resultado_numerico_nao_tem_passos():
    item = definida(sp.Float("2.19"), numerico=True)

    assert passos_tarefa(item) == [Passo(MENSAGEM_INDISPONIVEL)]


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "texto", "formula"),
    [
        ("1/x^2", "1", "∞", "1", "$1$"),
        (
            "e^(-x^2)",
            "-∞",
            "∞",
            "sqrt(pi) ≈ 1,7725",
            r"$\sqrt{\pi} \approx 1{,}7725$",
        ),
        ("x^(-x)", "1", "∞", "≈ 0,70417", r"$\approx 0{,}70417$"),
    ],
)
def test_integral_impropria_tem_texto_e_formula(
    expressao, inferior, superior, texto, formula
):
    item = processar_integral_definida(expressao, inferior, superior)

    assert texto_para_copia(item) == texto
    assert mathtext_resultado(item) == formula
    MathTextParser("agg").parse(formula)


def test_tarefa_do_grafico_definido_com_limite_infinito_tem_faixa_finita():
    resultado = processar_integral_definida("1/x^2", "1", "∞")

    dados = preparar_grafico_tarefa(resultado, "definida", "", "")

    assert dados.continua_direita
    assert sp.oo not in (dados.esquerda, dados.direita)
    assert float("inf") not in (dados.esquerda, dados.direita)
