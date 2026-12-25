import inspect
from dataclasses import dataclass

import pytest
import sympy as sp
import sympy.integrals.manualintegrate as manual
from matplotlib.mathtext import MathTextParser

from src.core.passos import (
    MENSAGEM_INDISPONIVEL,
    Passo,
    descricao_generica,
    gerar_passos,
    passos_da_regra,
    regra_conhecida,
    texto_passos,
)

x = sp.Symbol("x")

BASES_ABSTRATAS = {
    "Rule",
    "AtomicRule",
    "TrigRule",
    "HyperbolicRule",
    "OrthogonalPolyRule",
    "IRule",
}


def descricoes(passos):
    return [passo.descricao for passo in passos]


def passo_que_comeca(passos, inicio):
    return next(passo for passo in passos if passo.descricao.startswith(inicio))


def test_toda_regra_do_sympy_tem_texto_proprio():
    regras = [
        nome
        for nome, classe in vars(manual).items()
        if inspect.isclass(classe)
        and issubclass(classe, manual.Rule)
        and nome not in BASES_ABSTRATAS
    ]

    assert len(regras) > 50
    assert [nome for nome in regras if not regra_conhecida(nome)] == []


def test_substituicao_mostra_u_du_e_volta_a_x():
    passos = gerar_passos(x * sp.cos(x**2))

    substituicao = passo_que_comeca(passos, "Substituição u = x^2")
    assert substituicao.formula == r"u = x^{2},\quad du = 2 x\, dx"
    reescrita = passo_que_comeca(passos, "Reescrevendo a integral em função de u")
    assert reescrita.texto == "∫ (x*cos(x^2)) dx = ∫ (cos(u)/2) du"
    assert "Voltando à variável x com u = x^2" in descricoes(passos)
    assert passos[-1].texto == "∫ (x*cos(x^2)) dx = sin(x^2)/2 + C"


def test_substituicoes_encaixadas_usam_nomes_diferentes():
    passos = gerar_passos(x**3 / (x**2 + 1))

    assert "Substituição u = x^2" in descricoes(passos)
    assert "Substituição v = u + 1" in descricoes(passos)
    assert all("_u" not in (passo.texto or "") for passo in passos)


def test_substituicao_mostra_a_integral_em_x_mesmo_se_o_sympy_guardar_em_u():
    passos = gerar_passos(1 / (x**2 + 2 * x + 5))

    reescrita = passo_que_comeca(passos, "Reescrevendo a integral em função de u")
    assert reescrita.texto.startswith("∫ (1/(x^2 + 2*x + 5)) dx = ")
    assert all("_u" not in (passo.texto or "") for passo in passos)


def test_integracao_por_partes_mostra_u_e_dv():
    passos = gerar_passos(x * sp.exp(x))

    partes = passos[0]
    assert partes.descricao == "Integração por partes com u = x e dv = exp(x) dx"
    assert partes.formula == r"u = x,\quad dv = e^{x}\, dx"
    v = passo_que_comeca(passos, "Calculando v")
    assert v.texto == "v = ∫ (exp(x)) dx = exp(x)"
    formula = passo_que_comeca(passos, "Aplicando ∫ u dv = u·v − ∫ v du")
    assert formula.texto == "∫ (x*exp(x)) dx = x*exp(x) - ∫ (exp(x)) dx"
    assert passos[-1].texto == "∫ (x*exp(x)) dx = x*exp(x) - exp(x) + C"


def test_partes_ciclica_explica_que_a_integral_reaparece():
    passos = gerar_passos(sp.exp(x) * sp.sin(x))

    assert passos[0].descricao.startswith("Integração por partes cíclica")
    assert "Isolando a integral original na equação" in descricoes(passos)


def test_fracoes_parciais():
    passos = gerar_passos(1 / (x**2 - 1))

    assert passos[0].descricao.startswith("Frações parciais")
    assert passos[0].texto == ("∫ (1/(x^2 - 1)) dx = ∫ ((-1/(x + 1) + 1/(x - 1))/2) dx")
    assert passos[-1].texto == ("∫ (1/(x^2 - 1)) dx = log(x - 1)/2 - log(x + 1)/2 + C")


def test_linearidade_separa_soma_e_constantes():
    passos = gerar_passos(3 * x**2 + 2 * x)

    assert [(passo.descricao.split(":")[0], passo.nivel) for passo in passos] == [
        ("Linearidade", 0),
        ("Linearidade", 1),
        ("Regra da potência", 2),
        ("Linearidade", 1),
        ("Regra da potência", 2),
        ("Resultado, somando a constante de integração C", 0),
    ]
    assert passos[0].texto == "∫ (3*x^2 + 2*x) dx = ∫ (3*x^2) dx + ∫ (2*x) dx"
    assert passos[1].descricao == "Linearidade: a constante 3 sai da integral"
    assert passos[1].formula == r"\int 3 x^{2}\, dx = 3 \int x^{2}\, dx"
    assert passos[2].texto == "∫ (x^2) dx = x^3/3"


def test_constante_negativa_fica_antes_da_integral():
    passos = gerar_passos(-sp.cos(x) / 2)

    assert passos[0].formula == (
        r"\int \left(- \frac{\cos{\left(x \right)}}{2}\right)\, dx = "
        r"- \frac{1}{2} \int \cos{\left(x \right)}\, dx"
    )
    assert gerar_passos(-sp.cos(x))[0].formula.endswith(
        r"= -\int \cos{\left(x \right)}\, dx"
    )


@pytest.mark.parametrize(
    ("expressao", "inicio"),
    [
        (sp.sin(x) ** 2, "Identidade trigonométrica"),
        (sp.tan(x), "Identidade trigonométrica"),
        (x * (x + 1) ** 2, "Reescrita do integrando"),
    ],
)
def test_reescritas_dizem_o_motivo(expressao, inicio):
    assert gerar_passos(expressao)[0].descricao.startswith(inicio)


@dataclass
class RegraNova(manual.AtomicRule):
    """Regra que não existe no SymPy 1.14."""

    def eval(self):
        return self.variable**2


def test_regra_desconhecida_usa_texto_generico():
    passos = passos_da_regra(RegraNova(2 * x, x))

    assert passos == [
        Passo(
            descricao_generica("RegraNova"),
            r"\int 2 x\, dx = x^{2}",
            "∫ (2*x) dx = x^2",
        )
    ]
    assert "RegraNova" in passos[0].descricao


def test_regra_desconhecida_que_falha_mostra_so_a_integral():
    @dataclass
    class RegraQuebrada(manual.AtomicRule):
        def eval(self):
            raise NotImplementedError

    [passo] = passos_da_regra(RegraQuebrada(x, x))

    assert passo.texto == "∫ x dx"


@pytest.mark.parametrize("expressao", [sp.exp(x**x), sp.Abs(x), x + sp.exp(x**x)])
def test_sem_regra_conhecida_o_passo_a_passo_fica_indisponivel(expressao):
    assert gerar_passos(expressao) == [Passo(MENSAGEM_INDISPONIVEL)]
    assert MENSAGEM_INDISPONIVEL == "Passo a passo indisponível para esta integral"


def test_definida_termina_com_f_de_b_menos_f_de_a():
    passos = gerar_passos(3 * x**2 + 2 * x, sp.Integer(0), sp.Integer(2), 12)

    primitiva, final = passos[-2:]
    assert primitiva.texto == "F(x) = x^3 + x^2"
    assert final.descricao.startswith("Teorema Fundamental do Cálculo")
    assert "F(b) − F(a)" in final.descricao
    assert final.texto == (
        "∫ de 0 a 2 de (3*x^2 + 2*x) dx = F(b) - F(a) = (12) - (0) = 12"
    )
    assert final.formula.startswith(
        r"\int_{0}^{2} \left(3 x^{2} + 2 x\right)\, dx = F(b) - F(a)"
    )
    assert "C" not in final.texto


def test_definida_usa_limite_onde_a_primitiva_nao_existe():
    passos = gerar_passos(x * sp.log(x), sp.Integer(0), sp.Integer(1))

    assert passos[-1].texto.endswith("= (-1/4) - (0) = -1/4")


def test_definida_com_limites_invertidos():
    passos = gerar_passos(x, sp.Integer(2), sp.Integer(0), -2)

    assert passos[-1].texto.endswith("= (0) - (2) = -2")


@pytest.mark.parametrize(
    "expressao",
    [
        x * sp.cos(x**2),
        x * sp.exp(x),
        1 / (x**2 - 1),
        3 * x**2 + 2 * x,
        sp.exp(x) * sp.sin(x),
        sp.sin(x) ** 2,
        x**3 / (x**2 + 1),
        sp.sqrt(1 - x**2),
        sp.log(x),
        sp.tan(x),
        1 / (x**2 + 2 * x + 5),
        sp.sin(x) / x,
    ],
)
def test_formulas_sao_mathtext_valido(expressao):
    analisador = MathTextParser("agg")

    for passo in gerar_passos(expressao):
        assert passo.texto
        analisador.parse(f"${passo.formula}$")


def test_texto_passos_recua_por_nivel():
    passos = [Passo("Primeiro", "a", "a = 1"), Passo("Segundo", nivel=1)]

    assert texto_passos(passos) == "Primeiro\n    a = 1\n    Segundo"
