"""Exemplos prontos do menu Exemplos.

Só dados, sem Tkinter: a janela monta o menu a partir desta lista e cada
item apenas preenche o formulário.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Exemplo:
    rotulo: str
    tipo: str
    expressao: str
    inferior: str = ""
    superior: str = ""


EXEMPLOS = (
    Exemplo("Indefinida: x^2", "indefinida", "x^2"),
    Exemplo("Indefinida: sen(x)", "indefinida", "sen(x)"),
    Exemplo("Indefinida: x*ln(x)", "indefinida", "x*ln(x)"),
    Exemplo("Indefinida: raiz(x) + 1/x", "indefinida", "raiz(x) + 1/x"),
    Exemplo("Definida: x^2 de 0 a 2", "definida", "x^2", "0", "2"),
    Exemplo("Definida: sen(x) de 0 a pi", "definida", "sen(x)", "0", "pi"),
    Exemplo("Definida: 1/raiz(x) de 0 a 1", "definida", "1/raiz(x)", "0", "1"),
    Exemplo("Definida: ln(x) de 1 a e", "definida", "ln(x)", "1", "e"),
    Exemplo("Imprópria: 1/x^2 de 1 a ∞", "definida", "1/x^2", "1", "∞"),
    Exemplo("Imprópria: e^(-x^2) de -∞ a ∞", "definida", "e^(-x^2)", "-∞", "∞"),
)
