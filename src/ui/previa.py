"""Pré-visualização da expressão em notação matemática enquanto o usuário digita.

``formula_previa`` converte o texto em MathText sem depender do Tk. A classe
``PreviaExpressao`` só agenda e desenha; o desenho reaproveita
``renderizar_formula`` do painel de resultado.
"""

import sympy as sp
from sympy.printing.latex import LatexPrinter

from src.core.parser import parse_expressao
from src.ui import painel_resultado

ATRASO_PREVIA_MS = 300

_X = sp.Symbol("x")
_verificador_mathtext = None


class _ImpressoraLatex(LatexPrinter):
    """LaTeX que mostra a base do logaritmo, como em ``log10(x)``.

    Com a avaliação desligada, ``log(x, 10)`` fica com dois argumentos e o
    impressor padrão omitiria a base.
    """

    def _print_log(self, expr, exp=None):
        if len(expr.args) != 2:
            return super()._print_log(expr, exp)
        argumento, base = expr.args
        tex = r"\log_{%s}{\left(%s \right)}" % (
            self._print(base),
            self._print(argumento),
        )
        return tex if exp is None else r"%s^{%s}" % (tex, exp)


def _validar_mathtext(formula):
    global _verificador_mathtext
    if _verificador_mathtext is None:
        from matplotlib.mathtext import MathTextParser

        _verificador_mathtext = MathTextParser("agg")
    _verificador_mathtext.parse(formula)


def formula_previa(texto):
    """MathText da expressão digitada, ou ``None`` se não houver o que mostrar.

    Usa o mesmo ``parse_expressao`` do cálculo. A avaliação do SymPy fica
    desligada para a prévia mostrar o que foi digitado e para que entradas
    como ``9^9^9`` não calculem números gigantes na thread da interface.
    Expressão vazia, incompleta ou inválida devolve ``None``, sem mensagem:
    os erros só aparecem ao calcular.
    """
    if not texto or not texto.strip():
        return None
    try:
        with sp.evaluate(False):
            expressao = parse_expressao(texto)
            if not isinstance(expressao, sp.Expr) or expressao.free_symbols - {_X}:
                return None
            formula = f"${_ImpressoraLatex().doprint(expressao)}$"
        _validar_mathtext(formula)
    except Exception:  # noqa: BLE001 - qualquer falha só deixa a prévia vazia
        return None
    return formula


class PreviaExpressao:
    """Atualiza a prévia em ``area`` ~300 ms depois da última edição."""

    def __init__(self, raiz, area, variavel):
        self._raiz = raiz
        self._area = area
        self._variavel = variavel
        self._agendamento = None
        self._visualizacao = None
        self._formula = None

    def agendar(self, *_argumentos):
        """Reinicia a espera; serve de observador do ``trace`` da expressão."""
        self._cancelar_agendamento()
        self._agendamento = self._raiz.after(ATRASO_PREVIA_MS, self.atualizar)

    def atualizar(self):
        self._agendamento = None
        formula = formula_previa(self._variavel.get())
        if formula == self._formula:
            return
        self._descartar()
        if formula is None:
            return
        try:
            self._visualizacao = painel_resultado.renderizar_formula(
                self._area, formula, linha=0
            )
            self._formula = formula
        except Exception:  # noqa: BLE001, S110 - a prévia fica vazia
            pass

    def fechar(self):
        """Cancela a atualização pendente e descarta a figura."""
        self._cancelar_agendamento()
        self._descartar()

    def _cancelar_agendamento(self):
        if self._agendamento is not None:
            self._raiz.after_cancel(self._agendamento)
            self._agendamento = None

    def _descartar(self):
        self._formula = None
        if self._visualizacao is None:
            return
        try:
            self._visualizacao.destroy()
        finally:
            figura = getattr(self._visualizacao, "_figura_resultado", None)
            if figura is not None:
                figura.clear()
            self._visualizacao = None
