import sympy as sp

from src.ui.interface import (
    processar_integral_definida,
    processar_integral_indefinida,
)
from src.ui.tarefas import preparar_grafico_tarefa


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
