import re
from tokenize import TokenError

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

variaveis_permitidas = {
    "x": sp.Symbol("x"),
    "e": sp.E,
    "pi": sp.pi,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "log": sp.log,
    "log10": lambda x: sp.log(x, 10),
    "sqrt": sp.sqrt,
}

transformacoes = standard_transformations + (
    rationalize,
    convert_xor,
    implicit_multiplication_application,
)


# Nomes em português trocados pelos do SymPy. O nome só é trocado quando não
# faz parte de outra palavra; um número antes dele é aceito (ex.: "2sen(x)").
nomes_em_portugues = {
    "raiz": "sqrt",
    "sen": "sin",
    "tg": "tan",
    "ln": "log",
}

_padroes_portugues = [
    (re.compile(rf"(?<![a-z_]){nome}(?![a-z0-9_])"), traducao)
    for nome, traducao in nomes_em_portugues.items()
]


def normalizar_expressao(expressao: str) -> str:
    expressao = expressao.replace("\xa0", " ")
    expressao = expressao.strip()
    expressao = expressao.lower()

    expressao = expressao.replace("ˆ", "^")
    for padrao, traducao in _padroes_portugues:
        expressao = padrao.sub(traducao, expressao)

    return expressao


def parse_expressao(expressao: str):
    expressao = normalizar_expressao(expressao)

    if not expressao:
        raise ValueError("A expressão não deve estar vazia")

    try:
        return parse_expr(
            expressao, local_dict=variaveis_permitidas, transformations=transformacoes
        )

    except (SyntaxError, TypeError, ValueError, TokenError):
        raise ValueError("Expressão matemática inválida.")


def parse_limite(limite: str):
    """Converte o texto de um limite em uma expressão SymPy."""
    limite = normalizar_expressao(limite)

    if not limite:
        raise ValueError("Limite inválido: informe um valor.")

    constantes_permitidas = {
        nome: valor for nome, valor in variaveis_permitidas.items() if nome != "x"
    }

    try:
        return parse_expr(
            limite, local_dict=constantes_permitidas, transformations=transformacoes
        )

    except (SyntaxError, TypeError, ValueError, TokenError) as erro:
        raise ValueError("Limite inválido.") from erro
