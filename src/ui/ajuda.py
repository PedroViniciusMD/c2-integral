"""Textos dos diálogos Ajuda e Sobre, sem Tkinter.

As funções e constantes da Ajuda vêm de ``variaveis_permitidas`` e
``nomes_em_portugues`` do parser, e a versão vem de ``src.__version__``,
para que o texto nunca fique diferente do que a calculadora aceita.
"""

import sympy as sp

from src import __version__
from src.core.parser import INFINITO, nomes_em_portugues, variaveis_permitidas
from src.ui.despachante import TEMPO_LIMITE_CALCULO
from src.ui.historico import LIMITE_HISTORICO

NOME_APLICATIVO = "Calculadora de integrais"
LICENCA = "MIT"
URL_REPOSITORIO = "https://github.com/PedroViniciusMD/c2-integral"

TITULO_AJUDA = "Como escrever expressões"
TITULO_SOBRE = "Sobre"

VARIAVEL = "x"

# Descrição de cada nome do parser. Um nome novo em variaveis_permitidas
# aparece na Ajuda mesmo sem descrição; acrescente-a aqui.
DESCRICOES = {
    "e": "constante e (≈ 2,718)",
    "pi": "constante π (≈ 3,1416)",
    "sin": "seno",
    "cos": "cosseno",
    "tan": "tangente",
    "log": "logaritmo natural",
    "log10": "logaritmo na base 10",
    "sqrt": "raiz quadrada",
}

_OPERACOES = (
    ("+  -  *  /", "soma, subtração, multiplicação e divisão"),
    ("^  ou  **", "potência: x^2, e^(-x), x^(1/2)"),
    ("2x", "multiplicação implícita: 2x é o mesmo que 2*x"),
    ("( )", "agrupam partes da expressão: (x+1)*(2x-1)"),
    ("1/2, 0.5", "frações e números decimais (com ponto)"),
)


def _segundos(valor):
    return f"{valor:g}".replace(".", ",")


def _apelidos(nome):
    """Nomes em português que o parser troca por ``nome``."""
    return [
        apelido for apelido, original in nomes_em_portugues.items() if original == nome
    ]


def _constante(valor):
    return isinstance(valor, sp.Basic)


def funcoes_aceitas():
    """Pares ``(sintaxe, descrição)`` de cada função aceita pelo parser."""
    linhas = []
    for nome, valor in variaveis_permitidas.items():
        if nome == VARIAVEL or _constante(valor):
            continue
        formas = [f"{apelido}(x)" for apelido in _apelidos(nome)] + [f"{nome}(x)"]
        linhas.append((" ou ".join(formas), DESCRICOES.get(nome, "")))
    return linhas


def constantes_aceitas():
    """Pares ``(sintaxe, descrição)`` de cada constante aceita pelo parser."""
    return [
        (" ou ".join([*_apelidos(nome), nome]), DESCRICOES.get(nome, ""))
        for nome, valor in variaveis_permitidas.items()
        if nome != VARIAVEL and _constante(valor)
    ]


def infinitos_aceitos():
    """Pares ``(sintaxe, descrição)`` do infinito, aceito só nos limites."""
    formas = (INFINITO, "inf", "∞")
    return [
        (" ou ".join(formas), "infinito: de 1 a ∞ é uma integral imprópria"),
        (" ou ".join(f"-{forma}" for forma in formas), "menos infinito"),
    ]


def _recursos():
    return (
        ("Enter", "calcula, em qualquer campo do formulário"),
        (
            "Cancelar",
            "interrompe o cálculo em andamento; cada cálculo tem limite de "
            f"{_segundos(TEMPO_LIMITE_CALCULO)} s",
        ),
        ("Exemplos", "menu com integrais prontas que preenchem o formulário"),
        ("Pré-visualização", "mostra a expressão em notação matemática ao digitar"),
        (
            "Ver passo a passo",
            "mostra as técnicas usadas na resolução (substituição, partes...)",
        ),
        (
            "Histórico",
            f"guarda os últimos {LIMITE_HISTORICO} cálculos; clique num item "
            "para preenchê-lo de novo",
        ),
    )


def _secao(titulo, pares):
    largura = max(len(sintaxe) for sintaxe, _descricao in pares)
    linhas = [titulo]
    for sintaxe, descricao in pares:
        linhas.append(f"  {sintaxe.ljust(largura)}   {descricao}".rstrip())
    return "\n".join(linhas)


def texto_ajuda():
    """Dicionário de sintaxe mostrado em Ajuda > Como escrever expressões."""
    secoes = [
        "Variável\n"
        f"  {VARIAVEL} é a única variável aceita na expressão. Os limites de uma\n"
        "  integral definida são números, constantes ou infinito, sem x.",
        _secao("Operações", _OPERACOES),
        _secao("Funções", funcoes_aceitas()),
        _secao("Constantes", constantes_aceitas()),
        _secao("Infinito (só nos limites)", infinitos_aceitos()),
        "Maiúsculas e minúsculas são equivalentes: SEN(X) é o mesmo que sen(x).",
        _secao("Atalhos e recursos", _recursos()),
    ]
    return "\n\n".join(secoes)


def texto_versao():
    return f"Versão {__version__}"


def texto_licenca():
    return f"Licença {LICENCA}"
