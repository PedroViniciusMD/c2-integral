import numpy as np
import pytest
import sympy as sp

from src.ui.grafico import (
    criar_figura,
    faixa_definida,
    montar_figura,
    preparar_dados_grafico,
    validar_faixa,
)
from src.ui.interface import (
    ResultadoIntegral,
    processar_integral_definida,
    processar_integral_indefinida,
)


def _linhas_da_funcao(figura):
    return [linha for linha in figura.axes[0].lines if linha.get_gid() == "f"]


def _linhas_da_primitiva(figura):
    return [linha for linha in figura.axes[0].lines if linha.get_gid() == "F"]


def test_preparacao_numerica_nao_cria_figura(monkeypatch):
    from src.ui import grafico

    x = sp.Symbol("x")
    resultado = ResultadoIntegral(x**2, x**3 / 3)
    with monkeypatch.context() as alteracoes:
        alteracoes.setattr(
            grafico,
            "Figure",
            lambda *_argumentos, **_opcoes: (_ for _ in ()).throw(
                AssertionError("A preparação criou uma figura")
            ),
        )
        dados = preparar_dados_grafico(resultado, (-2, 2))

    figura = montar_figura(dados)

    assert figura.axes[0].get_xlim() == (-2, 2)
    assert np.allclose(
        _linhas_da_funcao(figura)[0].get_ydata(),
        _linhas_da_funcao(figura)[0].get_xdata() ** 2,
    )
    figura.clear()


def test_grafico_indefinido_usa_funcao_original_e_faixa_inicial():
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(x**2, x**3 / 3)

    figura = criar_figura(resultado, validar_faixa("-10", "10"))
    linha = _linhas_da_funcao(figura)[0]

    assert figura.axes[0].get_xlim() == (-10, 10)
    assert np.isclose(linha.get_ydata()[0], 100)
    assert np.isclose(linha.get_ydata()[-1], 100)
    figura.clear()


def test_faixa_editada_aceita_constantes_exatas():
    esquerda, direita = validar_faixa("-pi", "1/2")

    assert esquerda == -sp.pi
    assert direita == sp.Rational(1, 2)


@pytest.mark.parametrize(
    "esquerda,direita",
    [
        ("2", "1"),
        ("1", "1"),
        ("x", "2"),
        ("oo", "2"),
        ("1+", "2"),
    ],
)
def test_faixa_invalida_e_rejeitada(esquerda, direita):
    with pytest.raises(ValueError):
        validar_faixa(esquerda, direita)


def test_grafico_de_funcao_constante_tem_amostras_em_toda_faixa():
    figura = criar_figura(
        ResultadoIntegral(sp.Integer(3), 3 * sp.Symbol("x")), validar_faixa("-2", "2")
    )
    linha = _linhas_da_funcao(figura)[0]

    assert len(linha.get_xdata()) == len(linha.get_ydata())
    assert np.all(linha.get_ydata() == 3)
    figura.clear()


def test_amostras_complexas_nao_sao_convertidas_em_reais():
    x = sp.Symbol("x")
    figura = criar_figura(
        ResultadoIntegral(sp.sqrt(x), 2 * x ** sp.Rational(3, 2) / 3),
        validar_faixa("-1", "1"),
    )
    linha = _linhas_da_funcao(figura)[0]
    valores_x = np.asarray(linha.get_xdata())
    valores_y = np.asarray(linha.get_ydata())

    assert np.min(valores_x) == 0
    assert np.isfinite(valores_y).all()
    figura.clear()


def test_amostra_infinita_nao_e_desenhada_como_ponto_valido():
    x = sp.Symbol("x")
    figura = criar_figura(
        ResultadoIntegral(1 / x, sp.log(sp.Abs(x))),
        validar_faixa("-1", "1"),
    )
    trechos = _linhas_da_funcao(figura)

    assert len(trechos) == 2
    assert all(np.isfinite(linha.get_ydata()).all() for linha in trechos)
    assert np.max(trechos[0].get_xdata()) < 0
    assert np.min(trechos[1].get_xdata()) > 0
    figura.clear()


def test_faixa_definida_tem_margem_e_trata_limites_iguais():
    x = sp.Symbol("x")
    invertida = ResultadoIntegral(x, sp.Integer(-2), sp.Integer(2), sp.Integer(0))
    igual = ResultadoIntegral(x, sp.Integer(0), sp.Integer(1), sp.Integer(1))

    assert faixa_definida(invertida) == (-0.2, 2.2)
    esquerda, direita = faixa_definida(igual)
    assert esquerda < 1 < direita
    assert np.isfinite([esquerda, direita]).all()


def test_integral_definida_positiva_sombreia_somente_entre_limites():
    resultado = processar_integral_definida("x^2", "0", "2")

    figura = criar_figura(resultado)
    regioes = figura.axes[0].collections
    vertices = np.concatenate([caminho.vertices for caminho in regioes[0].get_paths()])

    assert len(regioes) == 1
    assert np.min(vertices[:, 0]) >= 0
    assert np.max(vertices[:, 0]) <= 2
    assert np.min(vertices[:, 1]) >= 0
    assert np.max(vertices[:, 1]) > 0
    assert sp.simplify(resultado.resultado - sp.Rational(8, 3)) == 0
    figura.clear()


def test_integral_definida_negativa_sombreia_abaixo_do_eixo():
    resultado = processar_integral_definida("-x^2", "0", "2")

    figura = criar_figura(resultado)
    regioes = figura.axes[0].collections
    vertices = np.concatenate([caminho.vertices for caminho in regioes[0].get_paths()])

    assert len(regioes) == 1
    assert np.min(vertices[:, 0]) >= 0
    assert np.max(vertices[:, 0]) <= 2
    assert np.max(vertices[:, 1]) <= 0
    assert np.min(vertices[:, 1]) < 0
    assert sp.simplify(resultado.resultado + sp.Rational(8, 3)) == 0
    figura.clear()


def test_cruzamento_do_eixo_distingue_contribuicoes():
    resultado = processar_integral_definida("x", "-1", "1")

    figura = criar_figura(resultado)
    regioes = figura.axes[0].collections
    vertices = [
        np.concatenate([caminho.vertices for caminho in regiao.get_paths()])
        for regiao in regioes
    ]

    assert len(regioes) == 2
    assert not np.array_equal(regioes[0].get_facecolor(), regioes[1].get_facecolor())
    assert any(
        np.min(pontos[:, 1]) >= 0 and np.max(pontos[:, 0]) > 0 for pontos in vertices
    )
    assert any(
        np.max(pontos[:, 1]) <= 0 and np.min(pontos[:, 0]) < 0 for pontos in vertices
    )
    assert all(np.min(pontos[:, 0]) >= -1 for pontos in vertices)
    assert all(np.max(pontos[:, 0]) <= 1 for pontos in vertices)
    assert sp.simplify(resultado.resultado) == 0
    figura.clear()


def test_limites_invertidos_preservam_regiao_e_indicam_orientacao():
    direto = processar_integral_definida("x^2", "0", "2")
    invertido = processar_integral_definida("x^2", "2", "0")

    figura_direta = criar_figura(direto)
    figura_invertida = criar_figura(invertido)
    caminho_direto = figura_direta.axes[0].collections[0].get_paths()[0]
    caminho_invertido = figura_invertida.axes[0].collections[0].get_paths()[0]

    assert np.array_equal(caminho_direto.vertices, caminho_invertido.vertices)
    assert "direita para a esquerda" in figura_invertida.axes[0].get_title()
    assert sp.simplify(direto.resultado + invertido.resultado) == 0
    assert sp.simplify(invertido.resultado + sp.Rational(8, 3)) == 0
    figura_direta.clear()
    figura_invertida.clear()


def test_limites_iguais_nao_criam_sombreado_artificial():
    resultado = processar_integral_definida("x^2", "1", "1")

    figura = criar_figura(resultado)

    assert len(figura.axes[0].collections) == 0
    assert sp.simplify(resultado.resultado) == 0
    figura.clear()


def test_integral_indefinida_nao_recebe_sombreado():
    resultado = processar_integral_indefinida("x^2")

    figura = criar_figura(resultado, validar_faixa("-10", "10"))

    assert len(figura.axes[0].collections) == 0
    assert figura.axes[0].get_title() == ""
    figura.clear()


def test_amostra_invalida_interrompe_sombreado():
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(
        sp.sin(x) / x, 2 * sp.Si(1), sp.Integer(-1), sp.Integer(1)
    )

    figura = criar_figura(resultado)
    regioes = figura.axes[0].collections
    caminhos = [caminho for regiao in regioes for caminho in regiao.get_paths()]

    assert len(caminhos) == 2
    assert all(np.isfinite(caminho.vertices).all() for caminho in caminhos)
    assert any(np.min(caminho.vertices[:, 0]) < 0 for caminho in caminhos)
    assert any(np.max(caminho.vertices[:, 0]) > 0 for caminho in caminhos)
    assert all(
        np.max(caminho.vertices[:, 0]) <= 0 or np.min(caminho.vertices[:, 0]) >= 0
        for caminho in caminhos
    )
    figura.clear()


def test_polo_fora_da_malha_nao_liga_lados_da_curva():
    x = sp.Symbol("x")
    polo = sp.Rational(1, 3)
    resultado = ResultadoIntegral(1 / (x - polo), sp.log(sp.Abs(x - polo)))

    figura = criar_figura(resultado, validar_faixa("0", "1"))
    trechos = [np.asarray(linha.get_xdata()) for linha in _linhas_da_funcao(figura)]

    assert len(trechos) == 2
    assert all(
        np.max(trecho) < float(polo) or np.min(trecho) > float(polo)
        for trecho in trechos
    )
    figura.clear()


@pytest.mark.parametrize(
    ("expressao", "esquerda", "direita", "polo"),
    [
        (lambda x: 1 / x, "-1", "1", 0),
        (lambda x: 1 / x**2, "-1", "1", 0),
        (lambda x: 1 / (x - 1), "0", "2", 1),
    ],
)
def test_assintotas_conhecidas_separam_a_curva(expressao, esquerda, direita, polo):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(expressao(x), sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa(esquerda, direita))
    trechos = [np.asarray(linha.get_xdata()) for linha in _linhas_da_funcao(figura)]

    assert len(trechos) == 2
    assert np.max(trechos[0]) < polo
    assert np.min(trechos[1]) > polo
    figura.clear()


@pytest.mark.parametrize(
    ("expressao", "inicio_valido"),
    [(sp.log, False), (sp.sqrt, True)],
)
def test_dominio_parcial_nao_desenha_x_negativo(expressao, inicio_valido):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(expressao(x), sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa("-2", "2"))
    trechos = _linhas_da_funcao(figura)
    amostras_x = np.asarray(trechos[0].get_xdata())

    assert len(trechos) == 1
    if inicio_valido:
        assert np.min(amostras_x) == 0
    else:
        assert np.min(amostras_x) > 0
    assert np.isfinite(trechos[0].get_ydata()).all()
    figura.clear()


@pytest.mark.parametrize(
    "expressao", [sp.sin, lambda x: x**2, lambda x: sp.exp(100 * x)]
)
def test_funcoes_continuas_nao_recebem_cortes_artificiais(expressao):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(expressao(x), sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa("-1", "1"))

    assert len(_linhas_da_funcao(figura)) == 1
    assert np.min(_linhas_da_funcao(figura)[0].get_xdata()) == -1
    assert np.max(_linhas_da_funcao(figura)[0].get_xdata()) == 1
    figura.clear()


def test_singularidade_convergente_na_extremidade_sombreia_trecho_finito():
    resultado = processar_integral_definida("1/raiz(x)", "0", "1")

    figura = criar_figura(resultado)
    eixo = figura.axes[0]
    pontos_curva = np.asarray(eixo.lines[0].get_xdata())
    caminhos = [
        caminho for regiao in eixo.collections for caminho in regiao.get_paths()
    ]

    assert sp.simplify(resultado.resultado - 2) == 0
    assert np.min(pontos_curva) > 0
    assert len(caminhos) >= 1
    assert all(np.min(caminho.vertices[:, 0]) > 0 for caminho in caminhos)
    assert all(np.isfinite(caminho.vertices).all() for caminho in caminhos)
    assert any("aproximado" in texto.get_text() for texto in eixo.texts)
    figura.clear()


@pytest.fixture
def sem_analise_simbolica(monkeypatch):
    from src.ui import grafico

    def analise_indisponivel(*_argumentos):
        raise NotImplementedError

    monkeypatch.setattr(grafico, "continuous_domain", analise_indisponivel)
    monkeypatch.setattr(grafico, "singularities", analise_indisponivel)


@pytest.mark.parametrize("polo", [sp.Rational(1, 800), sp.Rational(1, 3)])
def test_falha_da_analise_simbolica_usa_sondagem_numerica(sem_analise_simbolica, polo):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(1 / (x - polo), sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa("0", "1"))
    trechos = [np.asarray(linha.get_xdata()) for linha in _linhas_da_funcao(figura)]

    assert len(trechos) == 2
    assert np.max(trechos[0]) < float(polo)
    assert np.min(trechos[1]) > float(polo)
    figura.clear()


@pytest.mark.parametrize(
    ("expressao", "esquerda", "direita", "polo"),
    [
        (lambda x: 1 / x, "-1", "1", 0),
        (lambda x: 1 / x**2, "-1", "1", 0),
        (lambda x: 1 / (x - 1), "0", "2", 1),
    ],
)
def test_falha_simbolica_mantem_polos_amostrados_separados(
    sem_analise_simbolica, expressao, esquerda, direita, polo
):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(expressao(x), sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa(esquerda, direita))
    trechos = [np.asarray(linha.get_xdata()) for linha in _linhas_da_funcao(figura)]

    assert len(trechos) == 2
    assert np.max(trechos[0]) < polo
    assert np.min(trechos[1]) > polo
    figura.clear()


def test_sondagem_conservadora_preserva_crescimento_continuo(sem_analise_simbolica):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(
        (x - sp.Rational(1, 3)) * sp.exp(100 * x), sp.Integer(0)
    )

    figura = criar_figura(resultado, validar_faixa("-1", "1"))

    assert len(_linhas_da_funcao(figura)) == 1
    figura.clear()


def test_sondagem_nao_corta_transicao_continua_estreita(sem_analise_simbolica):
    x = sp.Symbol("x")
    centro = sp.Rational(33337, 100000)
    deslocamento = x - centro
    expressao = deslocamento / (deslocamento**2 + sp.Rational(1, 10**18))
    resultado = ResultadoIntegral(expressao, sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa("0", "1"))

    assert len(_linhas_da_funcao(figura)) == 1
    assert np.min(_linhas_da_funcao(figura)[0].get_xdata()) == 0
    assert np.max(_linhas_da_funcao(figura)[0].get_xdata()) == 1
    figura.clear()


def test_sondagem_numerica_descarta_amostras_complexas(sem_analise_simbolica):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(sp.sqrt(x), sp.Integer(0))

    figura = criar_figura(resultado, validar_faixa("-1", "1"))
    trechos = _linhas_da_funcao(figura)

    assert len(trechos) == 1
    assert np.min(trechos[0].get_xdata()) == 0
    assert np.isfinite(trechos[0].get_ydata()).all()
    figura.clear()


def test_singularidade_integravel_fora_da_malha_separa_curva_e_sombreado():
    x = sp.Symbol("x")
    polo = sp.Rational(1, 3)
    expressao = 1 / sp.sqrt(sp.Abs(x - polo))
    resultado = ResultadoIntegral(
        expressao,
        2 * (sp.sqrt(polo) + sp.sqrt(1 - polo)),
        sp.Integer(0),
        sp.Integer(1),
    )

    figura = criar_figura(resultado)
    eixo = figura.axes[0]
    trechos_curva = [np.asarray(linha.get_xdata()) for linha in eixo.lines]
    caminhos = [
        caminho for regiao in eixo.collections for caminho in regiao.get_paths()
    ]

    assert len(trechos_curva) == 2
    assert len(caminhos) == 2
    assert all(
        np.max(trecho) < float(polo) or np.min(trecho) > float(polo)
        for trecho in trechos_curva
    )
    assert all(
        np.max(caminho.vertices[:, 0]) < float(polo)
        or np.min(caminho.vertices[:, 0]) > float(polo)
        for caminho in caminhos
    )
    figura.clear()


def test_indefinida_amostra_funcao_e_primitiva():
    resultado = processar_integral_indefinida("x^2")

    dados = preparar_dados_grafico(resultado, validar_faixa("-2", "2"))

    assert len(dados.trechos) == 1
    assert len(dados.trechos_primitiva) == 1
    pontos, valores = dados.trechos_primitiva[0]
    assert pontos[0] == -2 and pontos[-1] == 2
    assert np.allclose(valores, pontos**3 / 3)


def test_definida_nao_amostra_primitiva():
    dados = preparar_dados_grafico(processar_integral_definida("x^2", "0", "2"))

    assert dados.trechos_primitiva == ()


@pytest.mark.parametrize(
    "primitiva",
    [
        lambda x: sp.Integral(x**x, x),
        lambda x: x + sp.Integral(sp.exp(x**3), x),
        lambda x: sp.Si(x),
        lambda x: sp.sqrt(x - 10),
    ],
    ids=["integral", "integral-parcial", "sem-numpy", "sem-valores-reais"],
)
def test_primitiva_que_nao_pode_ser_desenhada_fica_de_fora(primitiva):
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(x**2, primitiva(x))

    dados = preparar_dados_grafico(resultado, (-2, 2))
    figura = montar_figura(dados)

    assert len(dados.trechos) == 1
    assert dados.trechos_primitiva == ()
    assert len(_linhas_da_funcao(figura)) == 1
    assert _linhas_da_primitiva(figura) == []
    assert figura.axes[0].get_legend() is None
    figura.clear()


def test_falha_ao_amostrar_primitiva_mantem_grafico_de_f(monkeypatch):
    from src.ui import grafico

    lambdify_original = sp.lambdify
    x = sp.Symbol("x")
    primitiva = x**3 / 3

    def lambdify_falho(variavel, expressao, **opcoes):
        if expressao == primitiva:
            raise RuntimeError("falha simulada")
        return lambdify_original(variavel, expressao, **opcoes)

    monkeypatch.setattr(grafico.sp, "lambdify", lambdify_falho)
    dados = preparar_dados_grafico(ResultadoIntegral(x**2, primitiva), (-2, 2))

    assert len(dados.trechos) == 1
    assert dados.trechos_primitiva == ()


def test_primitiva_descontinua_e_separada_no_polo():
    x = sp.Symbol("x")
    resultado = ResultadoIntegral(1 / x**2, -1 / x)

    dados = preparar_dados_grafico(resultado, (-1, 1))

    assert len(dados.trechos_primitiva) == 2
    (pontos_esquerda, _), (pontos_direita, _) = dados.trechos_primitiva
    assert np.max(pontos_esquerda) < 0
    assert np.min(pontos_direita) > 0
    assert all(np.isfinite(valores).all() for _, valores in dados.trechos_primitiva)


def test_trecho_complexo_da_primitiva_nao_e_desenhado():
    resultado = processar_integral_indefinida("1/x")

    dados = preparar_dados_grafico(resultado, (-2, 2))

    assert len(dados.trechos) == 2
    assert len(dados.trechos_primitiva) == 1
    pontos, valores = dados.trechos_primitiva[0]
    assert np.min(pontos) > 0
    assert np.isfinite(valores).all()


def test_figura_indefinida_tem_cores_e_legenda_de_f_e_primitiva():
    x = sp.Symbol("x")
    dados = preparar_dados_grafico(ResultadoIntegral(1 / x**2, -1 / x), (-1, 1))

    figura = montar_figura(dados)
    linhas_f = _linhas_da_funcao(figura)
    linhas_primitiva = _linhas_da_primitiva(figura)
    legenda = figura.axes[0].get_legend()

    assert len(linhas_f) == 2
    assert len(linhas_primitiva) == 2
    assert {linha.get_color() for linha in linhas_f} == {"tab:blue"}
    assert {linha.get_color() for linha in linhas_primitiva} == {"tab:red"}
    assert [texto.get_text() for texto in legenda.get_texts()] == [
        "f(x)",
        "F(x) (C = 0)",
    ]
    figura.clear()


# Limites infinitos -------------------------
def _avisos_de_continuacao(figura):
    return [
        texto.get_text()
        for texto in figura.axes[0].texts
        if texto.get_gid() == "area_continua"
    ]


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "faixa"),
    [
        ("1/x^2", "1", "∞", (0.5, 11.0)),
        ("1/x^2", "∞", "1", (0.5, 11.0)),
        ("e^x", "-∞", "0", (-10.0, 0.5)),
        ("e^(-x^2)", "-∞", "∞", (-10.0, 10.0)),
        ("1/x^2", "100", "∞", (95.0, 200.0)),
    ],
)
def test_faixa_definida_com_limite_infinito_e_finita(
    expressao, inferior, superior, faixa
):
    resultado = processar_integral_definida(expressao, inferior, superior)

    esquerda, direita = faixa_definida(resultado)

    assert np.isfinite([esquerda, direita]).all()
    assert (esquerda, direita) == pytest.approx(faixa)


def test_faixa_de_um_a_infinito_nao_chega_ao_polo_em_zero():
    resultado = processar_integral_definida("1/x^2", "1", "∞")

    esquerda, _direita = faixa_definida(resultado)

    assert 0 < esquerda < 1


def test_limite_infinito_e_cortado_na_borda_da_faixa():
    resultado = processar_integral_definida("1/x^2", "1", "∞")

    dados = preparar_dados_grafico(resultado)

    assert dados.limites == (1.0, dados.direita)
    assert np.isfinite(dados.limites).all()
    assert not dados.continua_esquerda
    assert dados.continua_direita
    assert not dados.orientacao_invertida


def test_limites_infinitos_invertidos_indicam_orientacao_e_continuacao():
    resultado = processar_integral_definida("e^(-x^2)", "∞", "-∞")

    dados = preparar_dados_grafico(resultado)

    assert dados.limites == (dados.esquerda, dados.direita)
    assert dados.continua_esquerda and dados.continua_direita
    assert dados.orientacao_invertida


@pytest.mark.parametrize(
    ("inferior", "superior", "avisos"),
    [
        ("1", "∞", ["a área continua até +∞ →"]),
        ("-∞", "0", ["← a área continua até −∞"]),
        ("-∞", "∞", ["← a área continua até −∞", "a área continua até +∞ →"]),
    ],
)
def test_figura_avisa_que_a_area_continua(inferior, superior, avisos):
    resultado = processar_integral_definida("e^(-x^2)", inferior, superior)

    figura = criar_figura(resultado)

    assert _avisos_de_continuacao(figura) == avisos
    assert figura.axes[0].collections
    textos = [texto.get_text() for texto in figura.axes[0].texts]
    assert "Sombreado aproximado: trechos finitos" not in textos
    figura.clear()


def test_sombreado_vai_ate_a_borda_no_lado_infinito():
    resultado = processar_integral_definida("1/x^2", "1", "∞")
    figura = criar_figura(resultado)

    esquerda, direita = figura.axes[0].get_xlim()
    caminho = figura.axes[0].collections[0].get_paths()[0].vertices

    assert np.min(caminho[:, 0]) == pytest.approx(1.0)
    assert np.max(caminho[:, 0]) == pytest.approx(direita)
    assert esquerda < 1.0
    figura.clear()


def test_limites_finitos_nao_avisam_continuacao():
    resultado = processar_integral_definida("x^2", "0", "2")

    figura = criar_figura(resultado)

    assert _avisos_de_continuacao(figura) == []
    figura.clear()


@pytest.mark.parametrize(
    ("esquerda", "direita"), [("-oo", "2"), ("0", "∞"), ("-inf", "inf")]
)
def test_faixa_da_indefinida_nao_aceita_infinito(esquerda, direita):
    with pytest.raises(ValueError, match="finitos"):
        validar_faixa(esquerda, direita)


def _figura_de_x_ao_quadrado():
    x = sp.Symbol("x")
    return criar_figura(ResultadoIntegral(x**2, x**3 / 3), (-2, 2))


def test_salvar_figura_em_png_grava_imagem_com_150_dpi(tmp_path):
    from src.ui.grafico import salvar_figura

    figura = _figura_de_x_ao_quadrado()
    caminho = tmp_path / "grafico.png"
    pequeno = tmp_path / "pequeno.png"

    salvar_figura(figura, caminho)
    figura.savefig(pequeno, format="png", dpi=50, bbox_inches="tight")

    conteudo = caminho.read_bytes()
    assert conteudo.startswith(b"\x89PNG\r\n\x1a\n")
    largura = int.from_bytes(conteudo[16:20], "big")
    largura_pequena = int.from_bytes(pequeno.read_bytes()[16:20], "big")
    assert largura == pytest.approx(3 * largura_pequena, rel=0.05)
    figura.clear()


def test_salvar_figura_em_svg_grava_xml_com_a_curva(tmp_path):
    import xml.etree.ElementTree as ET

    from src.ui.grafico import salvar_figura

    figura = _figura_de_x_ao_quadrado()
    caminho = tmp_path / "grafico.SVG"

    salvar_figura(figura, str(caminho))

    raiz = ET.parse(caminho).getroot()
    assert raiz.tag == "{http://www.w3.org/2000/svg}svg"
    assert raiz.find(".//{http://www.w3.org/2000/svg}g[@id='f']") is not None
    figura.clear()


@pytest.mark.parametrize("nome", ["grafico.jpg", "grafico.pdf", "grafico"])
def test_salvar_figura_rejeita_extensao_desconhecida(tmp_path, nome):
    from src.ui.grafico import mensagem_erro_salvar, salvar_figura

    figura = _figura_de_x_ao_quadrado()
    caminho = tmp_path / nome

    with pytest.raises(ValueError, match=r"\.png ou \.svg") as erro:
        salvar_figura(figura, caminho)

    assert not caminho.exists()
    assert mensagem_erro_salvar(caminho, erro.value) == str(erro.value)
    figura.clear()


def test_salvar_figura_propaga_erro_de_gravacao(tmp_path):
    from src.ui.grafico import mensagem_erro_salvar, salvar_figura

    figura = _figura_de_x_ao_quadrado()
    caminho = tmp_path / "pasta-que-nao-existe" / "grafico.png"

    with pytest.raises(OSError) as erro:
        salvar_figura(figura, caminho)

    mensagem = mensagem_erro_salvar(caminho, erro.value)
    assert mensagem.startswith(f"Não foi possível salvar o gráfico em {caminho}: ")
    assert erro.value.strerror in mensagem
    figura.clear()


def test_mensagem_de_erro_de_gravacao_sem_strerror():
    from src.ui.grafico import mensagem_erro_salvar

    assert mensagem_erro_salvar("g.png", PermissionError()) == (
        "Não foi possível salvar o gráfico em g.png: PermissionError."
    )
