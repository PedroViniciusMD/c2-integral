import io
import re
import tokenize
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

# Só estes caracteres podem aparecer na entrada. Ficam de fora, entre outros,
# "_", aspas, colchetes, chaves, ";", ":", "=", "%" e "@".
_caracteres_permitidos = re.compile(r"[a-z0-9+\-*/^().,\s]*")

# Operadores aceitos depois da separação em tokens. O ponto só aparece dentro
# de números (ex.: "1.5"); fora deles seria acesso a atributo.
_operadores_permitidos = {"+", "-", "*", "/", "**", "^", "(", ")", ","}

# Também são aceitos:
# - nomes formados só por "x", "e" e dígitos, que o SymPy separa em produtos
#   (ex.: "xe" vira x*e e "x2" vira 2*x);
# - uma letra solta, que vira um símbolo e é rejeitada depois pela validação
#   com a mensagem "apenas a variável x". Nenhuma letra minúscula existe no
#   namespace do SymPy nem nos builtins do Python.
_nome_composto = re.compile(r"[xe][xe0-9]*|[a-z]")


def normalizar_expressao(expressao: str) -> str:
    expressao = expressao.replace("\xa0", " ")
    expressao = expressao.strip()
    expressao = expressao.lower()

    expressao = expressao.replace("ˆ", "^")
    for padrao, traducao in _padroes_portugues:
        expressao = padrao.sub(traducao, expressao)

    return expressao


def _nome_permitido(nome: str) -> bool:
    return nome in variaveis_permitidas or _nome_composto.fullmatch(nome) is not None


def validar_entrada_segura(texto: str, mensagem_invalida: str) -> None:
    """Rejeita entradas que o parse_expr poderia executar como código Python.

    Recebe o texto já normalizado e aceita apenas caracteres matemáticos, os
    operadores de _operadores_permitidos e os nomes de variaveis_permitidas.
    O erro começa com mensagem_invalida, a mensagem genérica do campo.
    """
    if not _caracteres_permitidos.fullmatch(texto):
        caractere = next(c for c in texto if not _caracteres_permitidos.fullmatch(c))
        raise ValueError(f"{mensagem_invalida} Caractere não permitido: {caractere!r}.")

    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(texto).readline))
    except (TokenError, SyntaxError) as erro:
        raise ValueError(mensagem_invalida) from erro

    for token in tokens:
        if token.type == tokenize.NAME and not _nome_permitido(token.string):
            raise ValueError(
                f"{mensagem_invalida} Nome não reconhecido: {token.string}."
            )
        if token.type == tokenize.OP and token.string not in _operadores_permitidos:
            raise ValueError(
                f"{mensagem_invalida} Operador não permitido: {token.string!r}."
            )
        if token.type == tokenize.ERRORTOKEN:
            raise ValueError(
                f"{mensagem_invalida} Caractere não permitido: {token.string!r}."
            )


def parse_expressao(expressao: str):
    expressao = normalizar_expressao(expressao)

    if not expressao:
        raise ValueError("A expressão não deve estar vazia")

    validar_entrada_segura(expressao, "Expressão matemática inválida.")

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

    validar_entrada_segura(limite, "Limite inválido.")

    constantes_permitidas = {
        nome: valor for nome, valor in variaveis_permitidas.items() if nome != "x"
    }

    try:
        return parse_expr(
            limite, local_dict=constantes_permitidas, transformations=transformacoes
        )

    except (SyntaxError, TypeError, ValueError, TokenError) as erro:
        raise ValueError("Limite inválido.") from erro
