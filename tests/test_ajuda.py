import re

import pytest

from src import __version__
from src.core.parser import (
    nomes_em_portugues,
    parse_expressao,
    parse_limite,
    variaveis_permitidas,
)
from src.ui import ajuda
from src.ui.despachante import TEMPO_LIMITE_CALCULO


def _sintaxes(pares):
    return {forma for sintaxe, _descricao in pares for forma in sintaxe.split(" ou ")}


def test_toda_funcao_e_constante_do_parser_aparece_na_ajuda():
    texto = ajuda.texto_ajuda()
    nomes = (set(variaveis_permitidas) - {"x"}) | set(nomes_em_portugues)

    for nome in nomes:
        assert re.search(rf"(?<![a-z0-9]){nome}(?![a-z0-9])", texto), nome


def test_funcoes_e_constantes_da_ajuda_sao_aceitas_pelo_parser():
    for forma in _sintaxes(ajuda.funcoes_aceitas()):
        parse_expressao(forma)
    for forma in _sintaxes(ajuda.constantes_aceitas()):
        parse_limite(forma)


def test_infinitos_da_ajuda_valem_nos_limites_e_nao_na_expressao():
    import sympy as sp

    formas = _sintaxes(ajuda.infinitos_aceitos())

    assert formas == {"oo", "inf", "∞", "-oo", "-inf", "-∞"}
    for forma in formas:
        assert parse_limite(forma) in (sp.oo, -sp.oo)
        with pytest.raises(ValueError, match="nos limites"):
            parse_expressao(forma)


def test_funcoes_listam_nome_em_portugues_e_nome_original():
    funcoes = dict(ajuda.funcoes_aceitas())

    assert funcoes["sen(x) ou sin(x)"] == "seno"
    assert funcoes["raiz(x) ou sqrt(x)"] == "raiz quadrada"
    assert funcoes["log10(x)"] == "logaritmo na base 10"
    assert dict(ajuda.constantes_aceitas())["pi"].startswith("constante π")


def test_toda_descricao_corresponde_a_um_nome_do_parser():
    assert set(ajuda.DESCRICOES) <= set(variaveis_permitidas)
    assert all(descricao for _sintaxe, descricao in ajuda.funcoes_aceitas())
    assert all(descricao for _sintaxe, descricao in ajuda.constantes_aceitas())


def test_funcao_nova_no_parser_aparece_mesmo_sem_descricao(monkeypatch):
    import sympy as sp

    from src.core import parser

    monkeypatch.setitem(parser.variaveis_permitidas, "exp", sp.exp)

    assert ("exp(x)", "") in ajuda.funcoes_aceitas()
    assert "exp(x)" in ajuda.texto_ajuda()


@pytest.mark.parametrize(
    "trecho",
    [
        "x é a única variável",
        "^  ou  **",
        "multiplicação implícita: 2x é o mesmo que 2*x",
        "Enter",
        "Cancelar",
        "Exemplos",
        "Pré-visualização",
        "Histórico",
        "Infinito (só nos limites)",
        "oo ou inf ou ∞",
        "-oo ou -inf ou -∞",
    ],
)
def test_ajuda_explica_sintaxe_e_recursos(trecho):
    assert trecho in ajuda.texto_ajuda()


def test_limite_de_tempo_da_ajuda_vem_do_codigo(monkeypatch):
    segundos = f"{TEMPO_LIMITE_CALCULO:g}".replace(".", ",")
    assert f"limite de {segundos} s" in ajuda.texto_ajuda()

    monkeypatch.setattr(ajuda, "TEMPO_LIMITE_CALCULO", 2.5)

    assert "limite de 2,5 s" in ajuda.texto_ajuda()


def test_versao_exibida_e_a_de_src_version():
    assert ajuda.texto_versao() == f"Versão {__version__}"


def test_sobre_tem_licenca_e_repositorio():
    assert ajuda.texto_licenca() == "Licença MIT"
    assert ajuda.URL_REPOSITORIO == "https://github.com/PedroViniciusMD/c2-integral"
