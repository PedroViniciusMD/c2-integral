from src.ui.historico import LIMITE_HISTORICO, Historico, ItemHistorico


def test_registra_do_mais_recente_para_o_mais_antigo():
    historico = Historico()

    historico.registrar("indefinida", "x^2", "", "", "x**3/3 + C")
    historico.registrar("definida", "x^2", "0", "2", "8/3")

    assert historico.itens == (
        ItemHistorico("definida", "x^2", "0", "2", "8/3"),
        ItemHistorico("indefinida", "x^2", "", "", "x**3/3 + C"),
    )


def test_guarda_no_maximo_os_ultimos_20():
    historico = Historico()

    for indice in range(LIMITE_HISTORICO + 5):
        historico.registrar("indefinida", f"x^{indice}", "", "", "r")

    assert LIMITE_HISTORICO == 20
    assert len(historico.itens) == 20
    assert historico.itens[0].expressao == "x^24"
    assert historico.itens[-1].expressao == "x^5"


def test_nao_repete_o_mesmo_calculo_em_sequencia():
    historico = Historico()

    assert historico.registrar("definida", "x^2", "0", "2", "8/3")
    assert not historico.registrar("definida", " x^2 ", "0", "2", "8/3")

    assert len(historico.itens) == 1


def test_repete_o_calculo_se_houve_outro_no_meio():
    historico = Historico()

    historico.registrar("indefinida", "x^2", "", "", "x**3/3 + C")
    historico.registrar("indefinida", "sen(x)", "", "", "-cos(x) + C")
    historico.registrar("indefinida", "x^2", "", "", "x**3/3 + C")

    assert [item.expressao for item in historico.itens] == ["x^2", "sen(x)", "x^2"]


def test_mesma_expressao_com_outro_tipo_ou_limite_nao_e_repeticao():
    historico = Historico()

    historico.registrar("indefinida", "x^2", "", "", "x**3/3 + C")
    historico.registrar("definida", "x^2", "0", "2", "8/3")
    historico.registrar("definida", "x^2", "0", "3", "9")

    assert len(historico.itens) == 3


def test_indefinida_ignora_limites_digitados():
    historico = Historico()

    historico.registrar("indefinida", "x^2", "0", "2", "x**3/3 + C")
    assert not historico.registrar("indefinida", "x^2", "1", "5", "x**3/3 + C")

    assert historico.itens == (
        ItemHistorico("indefinida", "x^2", "", "", "x**3/3 + C"),
    )


def test_limpar_remove_todos_os_itens():
    historico = Historico()
    historico.registrar("indefinida", "x^2", "", "", "x**3/3 + C")
    historico.registrar("definida", "x^2", "0", "2", "8/3")

    historico.limpar()

    assert historico.itens == ()
    assert historico.registrar("definida", "x^2", "0", "2", "8/3")


def test_rotulo_mostra_expressao_limites_e_resultado():
    indefinida = ItemHistorico("indefinida", "x^2", "", "", "x**3/3 + C")
    definida = ItemHistorico("definida", "sen(x)", "0", "pi", "2")

    assert indefinida.rotulo == "∫ x^2 dx = x**3/3 + C"
    assert definida.rotulo == "∫ sen(x) dx, de 0 a pi = 2"


def test_rotulo_mostra_valor_aproximado():
    exata = ItemHistorico("definida", "x^2", "0", "2", "8/3 ≈ 2,6667")
    numerica = ItemHistorico("definida", "e^(x^x)", "0", "1", "≈ 2,1975")

    assert exata.rotulo == "∫ x^2 dx, de 0 a 2 = 8/3 ≈ 2,6667"
    assert numerica.rotulo == "∫ e^(x^x) dx, de 0 a 1 ≈ 2,1975"


def test_limites_infinitos_aparecem_como_foram_digitados():
    historico = Historico()

    historico.registrar("definida", "1/x^2", "1", "∞", "1")
    historico.registrar("definida", "e^(-x^2)", "-inf", "oo", "sqrt(pi) ≈ 1,7725")

    assert [item.rotulo for item in historico.itens] == [
        "∫ e^(-x^2) dx, de -inf a oo = sqrt(pi) ≈ 1,7725",
        "∫ 1/x^2 dx, de 1 a ∞ = 1",
    ]
    assert historico.itens[1].superior == "∞"
