"""Trabalho pesado executado pelo despachante, sem nenhum widget Tk."""

import sympy as sp

from src.ui.grafico import preparar_dados_grafico, validar_faixa
from src.ui.interface import (
    processar_integral_definida,
    processar_integral_indefinida,
)


def calcular_tarefa(tipo, expressao, inferior, superior):
    """Calcula a integral e já prepara o texto e a fórmula do resultado."""
    if tipo == "definida":
        resultado = processar_integral_definida(expressao, inferior, superior)
    else:
        resultado = processar_integral_indefinida(expressao)
    texto = texto_para_copia(resultado)
    try:
        formula = mathtext_resultado(resultado)
    except Exception:  # noqa: BLE001 - sem fórmula, fica só o texto
        formula = None
    return resultado, texto, formula


def preparar_grafico_tarefa(resultado, tipo, esquerda, direita):
    """Amostra os dados do gráfico; a figura é montada na thread principal."""
    faixa = None
    if tipo == "indefinida":
        faixa = validar_faixa(esquerda, direita)
    return preparar_dados_grafico(resultado, faixa)


def texto_para_copia(resultado):
    """Produz texto simples do resultado sem alterar o valor simbólico."""
    texto = sp.sstr(resultado.resultado)
    return texto if resultado.limite_inferior is not None else f"{texto} + C"


def mathtext_resultado(resultado):
    """Produz notação matemática para a área de resultado."""
    expressao = sp.latex(resultado.resultado)
    if resultado.limite_inferior is None:
        expressao += " + C"
    return f"${expressao}$"
