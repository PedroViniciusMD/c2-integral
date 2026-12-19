import time
from types import SimpleNamespace

import pytest
from matplotlib.mathtext import MathTextParser

from src.ui.previa import ATRASO_PREVIA_MS, PreviaExpressao, formula_previa


@pytest.mark.parametrize(
    ("texto", "formula"),
    [
        ("x^2", "$x^{2}$"),
        ("sen(x)", r"$\sin{\left(x \right)}$"),
        ("raiz(x)", r"$\sqrt{x}$"),
        ("1/raiz(x)", r"$\frac{1}{\sqrt{x}}$"),
        ("e^(-x^2)", "$e^{- x^{2}}$"),
        ("2x + 3x", "$2 x + 3 x$"),
        ("log10(x)", r"$\log_{10}{\left(x \right)}$"),
        ("  X^2  ", "$x^{2}$"),
    ],
)
def test_expressao_valida_vira_mathtext(texto, formula):
    assert formula_previa(texto) == formula
    MathTextParser("agg").parse(formula)


@pytest.mark.parametrize(
    "texto",
    ["", "   ", "x^", "sen(x", "x^^2", "(x+1", "x + y", "1, 2", "x = 2", "#"],
)
def test_expressao_vazia_incompleta_ou_invalida_nao_tem_previa(texto):
    assert formula_previa(texto) is None


@pytest.mark.parametrize(
    "texto",
    [
        "__import__('os').system('touch /tmp/previa_invadida')",
        "().__class__.__bases__[0].__subclasses__()",
        "eval('1')",
        "exec('import os')",
        "open('arquivo')",
        "lambda: 1",
        "x.__class__",
    ],
)
def test_entrada_maliciosa_nao_executa_nada(texto, monkeypatch, tmp_path):
    import builtins

    chamadas = []
    for nome in ("__import__", "eval", "exec", "open"):
        original = getattr(builtins, nome)

        def espiao(*argumentos, _nome=nome, _original=original, **opcoes):
            if any("previa_invadida" in str(a) or a == "os" for a in argumentos):
                chamadas.append(_nome)
            return _original(*argumentos, **opcoes)

        monkeypatch.setattr(builtins, nome, espiao)

    assert formula_previa(texto) is None
    assert chamadas == []
    assert not (tmp_path / "previa_invadida").exists()


def test_potencias_gigantes_nao_sao_calculadas():
    inicio = time.monotonic()

    assert formula_previa("9^9^9") == "$9^{9^{9}}$"
    assert formula_previa("x^(10^10^10)") == "$x^{10^{10^{10}}}$"
    assert time.monotonic() - inicio < 2


class RaizAgendadora:
    def __init__(self):
        self.agendados = []

    def after(self, atraso, funcao):
        identificador = object()
        self.agendados.append((identificador, atraso, funcao))
        return identificador

    def after_cancel(self, identificador):
        self.agendados = [a for a in self.agendados if a[0] is not identificador]

    def executar(self):
        _identificador, _atraso, funcao = self.agendados.pop(0)
        funcao()


class Visualizacao:
    def __init__(self, formula, linha):
        self.formula = formula
        self.linha = linha
        self.destruido = False

    def destroy(self):
        self.destruido = True


@pytest.fixture
def previa(monkeypatch):
    from src.ui import painel_resultado

    desenhos = []

    def renderizar(_area, formula, linha=1):
        desenhos.append(Visualizacao(formula, linha))
        return desenhos[-1]

    monkeypatch.setattr(painel_resultado, "renderizar_formula", renderizar)
    variavel = SimpleNamespace(valor="")
    variavel.get = lambda: variavel.valor
    raiz = RaizAgendadora()
    return SimpleNamespace(
        raiz=raiz,
        variavel=variavel,
        desenhos=desenhos,
        objeto=PreviaExpressao(raiz, object(), variavel),
    )


def test_agendar_cancela_o_agendamento_anterior(previa):
    for texto in ("x", "x^", "x^2"):
        previa.variavel.valor = texto
        previa.objeto.agendar()

    assert [atraso for _id, atraso, _f in previa.raiz.agendados] == [ATRASO_PREVIA_MS]
    assert ATRASO_PREVIA_MS == 300

    previa.raiz.executar()

    assert [(d.formula, d.linha) for d in previa.desenhos] == [("$x^{2}$", 0)]


def test_mesma_formula_nao_e_redesenhada(previa):
    previa.variavel.valor = "x^2"
    previa.objeto.atualizar()
    previa.variavel.valor = "x^2 "
    previa.objeto.atualizar()

    assert len(previa.desenhos) == 1
    assert not previa.desenhos[0].destruido


def test_falha_ao_desenhar_deixa_previa_vazia_e_tenta_de_novo(previa, monkeypatch):
    from src.ui import painel_resultado

    renderizar = painel_resultado.renderizar_formula

    def falhar(*_argumentos, **_opcoes):
        raise RuntimeError("falha do canvas")

    monkeypatch.setattr(painel_resultado, "renderizar_formula", falhar)
    previa.variavel.valor = "x^2"
    previa.objeto.atualizar()

    monkeypatch.setattr(painel_resultado, "renderizar_formula", renderizar)
    previa.objeto.atualizar()

    assert [d.formula for d in previa.desenhos] == ["$x^{2}$"]


def test_fechar_cancela_agendamento_e_descarta_desenho(previa):
    previa.variavel.valor = "x^2"
    previa.objeto.atualizar()
    previa.objeto.agendar()

    previa.objeto.fechar()

    assert previa.raiz.agendados == []
    assert previa.desenhos[0].destruido


@pytest.mark.parametrize("texto", ["oo", "inf", "∞", "x + ∞", "e^(-x)*inf"])
def test_infinito_na_expressao_nao_tem_previa(texto):
    assert formula_previa(texto) is None
