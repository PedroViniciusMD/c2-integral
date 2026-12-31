import multiprocessing
import os
import pickle
import runpy
import subprocess
import sys
import time
from pathlib import Path
from queue import Queue
from threading import Event, get_ident
from types import SimpleNamespace

import pytest
import sympy as sp


@pytest.mark.parametrize("modulo", ["main", "src.ui.janela"])
def test_importar_modulo_nao_abre_janela_nem_executa_exemplos(modulo, tmp_path):
    ambiente = os.environ.copy()
    ambiente.pop("DISPLAY", None)
    ambiente["MPLCONFIGDIR"] = str(tmp_path / "matplotlib")
    ambiente["XDG_CACHE_HOME"] = str(tmp_path / "cache")

    processo = subprocess.run(
        [sys.executable, "-c", f"import {modulo}"],
        capture_output=True,
        text=True,
        env=ambiente,
        check=False,
    )

    assert processo.returncode == 0
    assert processo.stdout == ""
    aviso_fontes = "Matplotlib is building the font cache; this may take a moment.\n"
    assert processo.stderr.replace(aviso_fontes, "") == ""


@pytest.mark.parametrize(
    ("modo", "texto_copia", "formula"),
    [
        ("indefinida", "x**3/3 + C", r"$\frac{x^{3}}{3} + C$"),
        ("definida", "8/3 ≈ 2,6667", r"$\frac{8}{3} \approx 2{,}6667$"),
    ],
)
def test_resultado_tem_mathtext_e_copia_independentes(modo, texto_copia, formula):
    from matplotlib.mathtext import MathTextParser

    from src.ui.interface import (
        processar_integral_definida,
        processar_integral_indefinida,
    )
    from src.ui.tarefas import mathtext_resultado, texto_para_copia

    if modo == "definida":
        resultado = processar_integral_definida("x^2", "0", "2")
    else:
        resultado = processar_integral_indefinida("x^2")

    assert texto_para_copia(resultado) == texto_copia
    assert mathtext_resultado(resultado) == formula
    MathTextParser("agg").parse(formula)


class WidgetFalso:
    def __init__(self, parent=None, **opcoes):
        self.parent = parent
        self.opcoes = opcoes
        self.filhos = []
        self.visivel = False
        self.texto = ""
        if parent is not None:
            parent.filhos.append(self)

    def grid(self, **_opcoes):
        self.visivel = True

    def grid_remove(self):
        self.visivel = False

    def destroy(self):
        self.visivel = False
        self.destruido = True
        for filho in self.filhos:
            filho.destroy()

    def pack(self, **_opcoes):
        self.visivel = True

    def columnconfigure(self, *_args, **_opcoes):
        pass

    def rowconfigure(self, *_args, **_opcoes):
        pass

    def config(self, **opcoes):
        self.opcoes.update(opcoes)

    configure = config

    def bind(self, evento, funcao):
        self.opcoes.setdefault("ligacoes", {})[evento] = funcao

    def invoke(self):
        self.opcoes["variable"].set(self.opcoes["value"])
        self.opcoes["command"]()


class RaizFalsa(WidgetFalso):
    def __init__(self, *argumentos, **opcoes):
        super().__init__(*argumentos, **opcoes)
        self.agendados = []
        self.previas = []
        self.protocolos = {}

    def after(self, atraso, funcao):
        from src.ui.previa import ATRASO_PREVIA_MS

        # A prévia fica numa lista própria para não se misturar com a
        # consulta da fila de respostas, que os testes acompanham em agendados.
        identificador = object()
        lista = self.previas if atraso == ATRASO_PREVIA_MS else self.agendados
        lista.append((identificador, funcao))
        return identificador

    def after_cancel(self, identificador):
        self.agendados = [
            agendado for agendado in self.agendados if agendado[0] is not identificador
        ]
        self.previas = [
            agendado for agendado in self.previas if agendado[0] is not identificador
        ]

    def executar_previa(self):
        _identificador, funcao = self.previas.pop(0)
        funcao()

    def executar_agendado(self):
        if self.agendados:
            _identificador, funcao = self.agendados.pop(0)
            funcao()

    def protocol(self, nome, funcao):
        self.protocolos[nome] = funcao

    def clipboard_clear(self):
        self.area_transferencia = ""

    def clipboard_append(self, texto):
        self.area_transferencia += texto

    def clipboard_get(self):
        return self.area_transferencia

    def title(self, _titulo):
        pass

    def focus_set(self):
        pass

    def mainloop(self):
        pass


class EntradaFalsa(WidgetFalso):
    def insert(self, _indice, texto):
        variavel = self.opcoes.get("textvariable")
        if variavel is None:
            self.texto = texto
        else:
            variavel.set(texto)

    def get(self):
        variavel = self.opcoes.get("textvariable")
        return self.texto if variavel is None else variavel.get()


class TextoFalso(WidgetFalso):
    def delete(self, _inicio, _fim):
        if self.opcoes.get("state") == "disabled":
            raise AssertionError("O texto deve ser habilitado antes da edição")
        self.texto = ""

    def insert(self, _indice, texto):
        if self.opcoes.get("state") == "disabled":
            raise AssertionError("O texto deve ser habilitado antes da edição")
        self.texto = texto

    def get(self, _inicio, _fim):
        return self.texto

    def yview(self, *_args):
        pass

    def yview_moveto(self, _fracao):
        pass


class BarraRolagemFalsa(WidgetFalso):
    def set(self, *_args):
        pass


class BotaoFalso(WidgetFalso):
    def invoke(self):
        if self.opcoes.get("state") == "disabled":
            return
        self.opcoes["command"]()
        raiz = self
        while raiz.parent is not None:
            raiz = raiz.parent
        raiz.executar_agendado()


class ListboxFalsa(WidgetFalso):
    def __init__(self, parent=None, **opcoes):
        super().__init__(parent, **opcoes)
        self.linhas = []
        self.selecao = ()

    def delete(self, _inicio, _fim):
        self.linhas = []
        self.selecao = ()

    def insert(self, _indice, texto):
        self.linhas.append(texto)

    def curselection(self):
        return self.selecao

    def yview(self, *_args):
        pass

    def clicar(self, indice):
        """Seleciona a linha e dispara o evento, como um clique do usuário."""
        self.selecao = (indice,)
        self.opcoes["ligacoes"]["<<ListboxSelect>>"](SimpleNamespace(widget=self))


class ToplevelFalsa(WidgetFalso):
    def __init__(self, parent=None, **opcoes):
        super().__init__(parent, **opcoes)
        self.visivel = True
        self.destruido = False
        self.titulo = None
        self.com_grab = False
        self.protocolos = {}

    def title(self, titulo):
        self.titulo = titulo

    def resizable(self, *_args):
        pass

    def transient(self, mestre):
        self.mestre = mestre

    def protocol(self, nome, funcao):
        self.protocolos[nome] = funcao

    def lift(self):
        pass

    def focus_set(self):
        pass

    def grab_set(self):
        self.com_grab = True

    def grab_release(self):
        self.com_grab = False

    def destroy(self):
        self.com_grab = False
        super().destroy()


class MenuFalso:
    def __init__(self, master=None, **opcoes):
        self.master = master
        self.opcoes = opcoes
        self.itens = []

    def add_cascade(self, **opcoes):
        self.itens.append(("cascade", opcoes))

    def add_command(self, **opcoes):
        self.itens.append(("command", opcoes))

    def add_separator(self):
        self.itens.append(("separator", {}))


class VariavelFalsa:
    def __init__(self, value="", **_opcoes):
        self.valor = value
        self.observadores = []

    def get(self):
        return self.valor

    def set(self, valor):
        self.valor = valor
        for observador in self.observadores:
            observador("", "", "write")

    def trace_add(self, _modo, observador):
        self.observadores.append(observador)


class DespachanteFalso:
    automatico = True
    instancia = None

    def __init__(self):
        self.respostas = Queue()
        self.versoes = {"calculo": 0, "grafico": 0, "passos": 0}
        self.tarefas = []
        self.encerrado = False
        type(self).instancia = self

    def invalidar(self, *tipos):
        for tipo in tipos:
            self.versoes[tipo] += 1
        self.tarefas = [
            tarefa for tarefa in self.tarefas if tarefa[1] == self.versoes[tarefa[0]]
        ]

    def enviar(self, tipo, operacao, argumentos, invalidar=(), em_processo=False):
        self.invalidar(*invalidar, tipo)
        identificador = self.versoes[tipo]
        self.tarefas.append((tipo, identificador, operacao, argumentos))
        if self.automatico:
            self.executar_proxima()
        return identificador

    def executar_proxima(self):
        self.concluir(self.tarefas.pop(0))

    def concluir(self, tarefa):
        tipo, identificador, operacao, argumentos = tarefa
        try:
            resposta = operacao(*argumentos)
            erro = None
        except (ValueError, TypeError) as excecao:
            resposta = None
            erro = (str(excecao), getattr(excecao, "campo_entrada", None))
        except Exception:  # noqa: BLE001 - reproduz o worker da janela
            resposta = None
            erro = (None, None)
        self.respostas.put((tipo, identificador, resposta, erro))

    def atual(self, tipo, identificador):
        return not self.encerrado and self.versoes[tipo] == identificador

    def tem_trabalho(self):
        return bool(self.tarefas or not self.respostas.empty())

    def fechar(self):
        self.encerrado = True
        self.tarefas.clear()


class DespachanteControlado(DespachanteFalso):
    automatico = False


def descendentes(widget):
    for filho in widget.filhos:
        yield filho
        yield from descendentes(filho)


def visivel(widget):
    return widget.visivel and (widget.parent is None or visivel(widget.parent))


def encontrar_texto(raiz, texto):
    return next(
        widget for widget in descendentes(raiz) if widget.opcoes.get("text") == texto
    )


def encontrar_nome(raiz, nome):
    return next(
        widget for widget in descendentes(raiz) if widget.opcoes.get("name") == nome
    )


def resultado_textual(raiz):
    return encontrar_nome(raiz, "resultado_textual")


def estado_calculo(raiz):
    return encontrar_nome(raiz, "estado_calculo").opcoes["text"]


def entrada_do_campo(raiz, titulo):
    nomes = {
        "Expressão": "entrada_expressao",
        "Limite inferior": "entrada_inferior",
        "Limite superior": "entrada_superior",
    }
    return encontrar_nome(raiz, nomes[titulo])


def botao(raiz, texto):
    return next(
        widget
        for widget in descendentes(raiz)
        if isinstance(widget, BotaoFalso) and widget.opcoes.get("text") == texto
    )


def erro_do_campo(raiz, titulo):
    nomes = {
        "Expressão": "erro_expressao",
        "Limite inferior": "erro_inferior",
        "Limite superior": "erro_superior",
        "Mensagens": "mensagem_geral",
    }
    return encontrar_nome(raiz, nomes[titulo])


def texto_visivel(raiz, texto):
    return any(
        widget.opcoes.get("text") == texto and visivel(widget)
        for widget in descendentes(raiz)
    ) or any(
        isinstance(widget, TextoFalso)
        and widget.get("1.0", "end-1c") == texto
        and visivel(widget)
        for widget in descendentes(raiz)
    )


def montar_janela_falsa(monkeypatch, classe_despachante):
    from src.ui import (
        acoes,
        dialogos,
        formulario,
        janela,
        menus,
        painel_grafico,
        painel_historico,
        painel_resultado,
    )

    tk_falso = SimpleNamespace(
        Tk=RaizFalsa,
        Frame=WidgetFalso,
        Label=WidgetFalso,
        Entry=EntradaFalsa,
        Text=TextoFalso,
        Scrollbar=BarraRolagemFalsa,
        Button=BotaoFalso,
        Radiobutton=WidgetFalso,
        StringVar=VariavelFalsa,
        Menu=MenuFalso,
        Listbox=ListboxFalsa,
        Toplevel=ToplevelFalsa,
        TclError=RuntimeError,
    )
    for modulo in (
        janela,
        formulario,
        acoes,
        painel_resultado,
        painel_grafico,
        painel_historico,
        menus,
        dialogos,
    ):
        monkeypatch.setattr(modulo, "tk", tk_falso)
    monkeypatch.setattr(janela, "Despachante", classe_despachante)
    raiz = RaizFalsa()
    raiz.visivel = True
    janela.criar_janela(raiz)
    raiz.despachante = classe_despachante.instancia
    return raiz


@pytest.fixture
def janela_sem_tela(monkeypatch):
    return montar_janela_falsa(monkeypatch, DespachanteFalso)


@pytest.fixture
def janela_controlada(monkeypatch):
    return montar_janela_falsa(monkeypatch, DespachanteControlado)


@pytest.fixture
def renderizacao_falha(monkeypatch):
    from src.ui import painel_resultado

    def falhar(_area, _formula):
        raise RuntimeError("falha do canvas")

    monkeypatch.setattr(painel_resultado, "renderizar_formula", falhar)


def test_janela_inicia_indefinida_com_expressao_e_sem_limites(janela_sem_tela):
    widgets = list(descendentes(janela_sem_tela))
    rotulos = {
        widget.opcoes.get("text"): widget
        for widget in widgets
        if "text" in widget.opcoes
    }
    botoes = [widget for widget in widgets if "value" in widget.opcoes]

    assert visivel(rotulos["Expressão"])
    assert not visivel(rotulos["Limite inferior"])
    assert not visivel(rotulos["Limite superior"])
    assert visivel(rotulos["Mensagens"])
    assert visivel(rotulos["Resultado"])
    assert visivel(rotulos["Gráfico"])
    assert (
        next(botao for botao in botoes if botao.opcoes["text"] == "Indefinida")
        .opcoes["variable"]
        .get()
        == "indefinida"
    )


def test_alternar_tipo_preserva_expressao_e_limites_digitados(janela_sem_tela):
    widgets = list(descendentes(janela_sem_tela))
    rotulos = {
        widget.opcoes.get("text"): widget
        for widget in widgets
        if "text" in widget.opcoes
    }
    botoes = {
        widget.opcoes["text"]: widget for widget in widgets if "value" in widget.opcoes
    }

    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botoes["Definida"].invoke()
    assert visivel(rotulos["Limite inferior"])
    assert visivel(rotulos["Limite superior"])
    assert visivel(entrada_do_campo(janela_sem_tela, "Limite inferior"))
    assert visivel(entrada_do_campo(janela_sem_tela, "Limite superior"))

    entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, "1/2")
    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, "pi")
    botoes["Indefinida"].invoke()
    assert visivel(rotulos["Expressão"])
    assert not visivel(rotulos["Limite inferior"])
    assert not visivel(rotulos["Limite superior"])

    botoes["Definida"].invoke()
    assert entrada_do_campo(janela_sem_tela, "Expressão").get() == "x^2"
    assert entrada_do_campo(janela_sem_tela, "Limite inferior").get() == "1/2"
    assert entrada_do_campo(janela_sem_tela, "Limite superior").get() == "pi"


def test_executar_main_inicia_uma_janela_depois_do_freeze_support(monkeypatch):
    from src.ui import janela

    chamadas = []
    monkeypatch.setattr(
        multiprocessing, "freeze_support", lambda: chamadas.append("freeze")
    )
    monkeypatch.setattr(janela, "abrir_janela", lambda: chamadas.append("abrir"))

    runpy.run_module("main", run_name="__main__")

    assert chamadas == ["freeze", "abrir"]


def test_main_chama_freeze_support_antes_de_importar_a_interface():
    codigo = (Path(__file__).parents[1] / "main.py").read_text(encoding="utf-8")

    assert codigo.index("freeze_support()") < codigo.index("src.ui")


def test_calcular_indefinida_mostra_resultado_e_permite_copiar(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_resultado

    formulas = []
    monkeypatch.setattr(
        painel_resultado,
        "renderizar_formula",
        lambda _area, formula: formulas.append(formula) or WidgetFalso(),
    )
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert formulas == [r"$\frac{x^{3}}{3} + C$"]
    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == ("x**3/3 + C")
    assert visivel(resultado_textual(janela_sem_tela))
    assert resultado_textual(janela_sem_tela).opcoes["state"] == "disabled"
    assert janela_sem_tela.clipboard_get() == "x**3/3 + C"


@pytest.mark.parametrize(
    ("expressao", "inferior", "superior", "formula", "copia"),
    [
        (
            "x^2",
            "0",
            "2",
            r"$\frac{8}{3} \approx 2{,}6667$",
            "8/3 ≈ 2,6667",
        ),
        ("1/raiz(x)", "0", "1", "$2$", "2"),
    ],
)
def test_calcular_definida_exibe_resultado_exato_e_copia(
    janela_sem_tela, monkeypatch, expressao, inferior, superior, formula, copia
):
    from src.ui import painel_resultado

    formulas = []
    monkeypatch.setattr(
        painel_resultado,
        "renderizar_formula",
        lambda _area, valor: formulas.append(valor) or WidgetFalso(),
    )
    encontrar_texto(janela_sem_tela, "Definida").invoke()
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, expressao)
    entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, inferior)
    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, superior)

    botao(janela_sem_tela, "Calcular").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert formulas == [formula]
    assert janela_sem_tela.clipboard_get() == copia


def test_definida_sem_solucao_simbolica_mostra_valor_numerico(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_resultado

    formulas = []
    monkeypatch.setattr(
        painel_resultado,
        "renderizar_formula",
        lambda _area, valor: formulas.append(valor) or WidgetFalso(),
    )

    calcular(janela_sem_tela, "definida", "e^(x^x)", "0", "1")
    botao(janela_sem_tela, "Copiar").invoke()

    aviso = encontrar_nome(janela_sem_tela, "aviso_resultado")
    assert aviso.opcoes["text"] == "Sem solução simbólica. Valor numérico aproximado:"
    assert visivel(aviso)
    assert texto_visivel(janela_sem_tela, "≈ 2,1975")
    assert formulas == [r"$\approx 2{,}1975$"]
    assert janela_sem_tela.clipboard_get() == "≈ 2,1975"
    assert erro_do_campo(janela_sem_tela, "Mensagens").opcoes["text"] == ""
    assert lista_historico(janela_sem_tela).linhas == [
        "∫ e^(x^x) dx, de 0 a 1 ≈ 2,1975"
    ]


def test_aviso_numerico_some_no_proximo_resultado_exato(
    janela_sem_tela, renderizacao_falha
):
    calcular(janela_sem_tela, "definida", "e^(x^x)", "0", "1")
    aviso = encontrar_nome(janela_sem_tela, "aviso_resultado")
    assert visivel(aviso)

    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()

    assert not visivel(aviso)
    assert aviso.opcoes["text"] == ""
    assert texto_visivel(janela_sem_tela, "1/3 ≈ 0,33333")


def test_definida_divergente_sem_solucao_simbolica_mostra_erro(janela_sem_tela):
    calcular(janela_sem_tela, "definida", "x^x/sen(x)", "0", "1")

    mensagem = erro_do_campo(janela_sem_tela, "Mensagens").opcoes["text"]
    assert "divergente" in mensagem
    assert not visivel(encontrar_nome(janela_sem_tela, "aviso_resultado"))
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"
    assert lista_historico(janela_sem_tela).linhas == []


def test_falha_de_renderizacao_preserva_resultado_textual_e_copia(
    janela_sem_tela, renderizacao_falha
):
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")

    botao(janela_sem_tela, "Calcular").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert janela_sem_tela.clipboard_get() == "x**3/3 + C"


def test_resultado_extenso_permanece_completo_apos_renderizacao(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_resultado, tarefas
    from src.ui.interface import processar_integral_indefinida

    expressao = "+".join(f"x^{potencia}" for potencia in range(2, 20))
    esperado = tarefas.texto_para_copia(processar_integral_indefinida(expressao))
    formulas = []
    monkeypatch.setattr(
        painel_resultado,
        "renderizar_formula",
        lambda _area, formula: formulas.append(formula) or WidgetFalso(),
    )
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, expressao)

    botao(janela_sem_tela, "Calcular").invoke()

    campo = resultado_textual(janela_sem_tela)
    assert len(esperado) > 100
    assert len(formulas) == 1
    assert campo.get("1.0", "end-1c") == esperado
    assert campo.opcoes["state"] == "disabled"
    assert campo.opcoes["wrap"] == "char"
    assert visivel(campo)
    assert callable(campo.opcoes["yscrollcommand"])
    assert any(
        isinstance(widget, BarraRolagemFalsa) and visivel(widget)
        for widget in descendentes(janela_sem_tela)
    )


@pytest.mark.parametrize(
    ("modo", "expressao", "inferior", "superior", "campo", "mensagem"),
    [
        ("indefinida", "x^^2", "", "", "Expressão", "Expressão"),
        ("definida", "x", "1+", "2", "Limite inferior", "Limite inválido"),
        ("definida", "x", "0", "1+", "Limite superior", "Limite inválido"),
        ("definida", "raiz(x)", "-1", "1", "Mensagens", "domínio real"),
        ("definida", "1/x", "-1", "1", "Mensagens", "A integral diverge."),
        ("indefinida", "e^(x^x)", "", "", "Mensagens", "não resolvida"),
    ],
)
def test_erro_aparece_no_local_adequado_sem_apagar_entradas(
    janela_sem_tela, modo, expressao, inferior, superior, campo, mensagem
):
    if modo == "definida":
        encontrar_texto(janela_sem_tela, "Definida").invoke()
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, expressao)
    if modo == "definida":
        entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, inferior)
        entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, superior)

    botao(janela_sem_tela, "Calcular").invoke()

    assert mensagem in erro_do_campo(janela_sem_tela, campo).opcoes["text"]
    assert entrada_do_campo(janela_sem_tela, "Expressão").get() == expressao
    if modo == "definida":
        assert entrada_do_campo(janela_sem_tela, "Limite inferior").get() == inferior
        assert entrada_do_campo(janela_sem_tela, "Limite superior").get() == superior
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"


def test_editar_entrada_ou_mudar_modo_limpa_resultado_anterior(
    janela_sem_tela, renderizacao_falha
):
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    assert texto_visivel(janela_sem_tela, "x**3/3 + C")

    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x")
    assert not texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == ""
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"

    botao(janela_sem_tela, "Calcular").invoke()
    assert texto_visivel(janela_sem_tela, "x**2/2 + C")
    encontrar_texto(janela_sem_tela, "Definida").invoke()
    assert not texto_visivel(janela_sem_tela, "x**2/2 + C")
    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == ""
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"


def test_editar_limite_limpa_resultado_definido(janela_sem_tela, renderizacao_falha):
    encontrar_texto(janela_sem_tela, "Definida").invoke()
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, "0")
    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, "2")
    botao(janela_sem_tela, "Calcular").invoke()
    assert texto_visivel(janela_sem_tela, "8/3 ≈ 2,6667")

    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, "3")

    assert not texto_visivel(janela_sem_tela, "8/3 ≈ 2,6667")
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"


def test_editar_entrada_limpa_mensagem_de_erro(janela_sem_tela):
    entrada = entrada_do_campo(janela_sem_tela, "Expressão")
    entrada.insert(0, "x^^2")
    botao(janela_sem_tela, "Calcular").invoke()
    assert erro_do_campo(janela_sem_tela, "Expressão").opcoes["text"]

    entrada.insert(0, "x^2")

    assert erro_do_campo(janela_sem_tela, "Expressão").opcoes["text"] == ""


def test_faixa_indefinida_pode_ser_atualizada_sem_recalcular(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    graficos = []
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda _area, figura: graficos.append(figura) or WidgetFalso(),
    )
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()

    assert graficos[-1].axes[0].get_xlim() == (-10, 10)
    encontrar_nome(janela_sem_tela, "faixa_esquerda").insert(0, "-2")
    encontrar_nome(janela_sem_tela, "faixa_direita").insert(0, "2")
    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    botao(janela_sem_tela, "Atualizar gráfico").invoke()

    assert graficos[-1].axes[0].get_xlim() == (-2, 2)
    assert len(graficos) == 2


def test_faixa_invalida_preserva_resultado_e_copia(janela_sem_tela, monkeypatch):
    from src.ui import painel_grafico, painel_resultado

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    encontrar_nome(janela_sem_tela, "faixa_esquerda").insert(0, "3")
    encontrar_nome(janela_sem_tela, "faixa_direita").insert(0, "2")
    botao(janela_sem_tela, "Atualizar gráfico").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert encontrar_nome(janela_sem_tela, "erro_faixa").opcoes["text"]
    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert janela_sem_tela.clipboard_get() == "x**3/3 + C"


def test_atualizar_faixa_nao_repete_calculo_da_integral(janela_sem_tela, monkeypatch):
    from src.ui import painel_grafico, painel_resultado, tarefas

    original = tarefas.processar_integral_indefinida
    chamadas = []

    def processar(texto):
        chamadas.append(texto)
        return original(texto)

    monkeypatch.setattr(tarefas, "processar_integral_indefinida", processar)
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    encontrar_nome(janela_sem_tela, "faixa_esquerda").insert(0, "-2")
    botao(janela_sem_tela, "Atualizar gráfico").invoke()

    assert chamadas == ["x^2"]


def test_grafico_definido_usa_limites_e_oculta_faixa_editavel(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    figuras = []
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda _area, figura: figuras.append(figura) or WidgetFalso(),
    )
    encontrar_texto(janela_sem_tela, "Definida").invoke()
    assert not visivel(encontrar_nome(janela_sem_tela, "faixa_esquerda"))
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, "2")
    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, "0")
    botao(janela_sem_tela, "Calcular").invoke()

    assert figuras[-1].axes[0].get_xlim() == (-0.2, 2.2)
    assert texto_visivel(janela_sem_tela, "-8/3 ≈ -2,6667")


def test_integral_impropria_mostra_resultado_grafico_finito_e_historico(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    figuras = []
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda _area, figura: figuras.append(figura) or WidgetFalso(),
    )
    escolher_exemplo(janela_sem_tela, "Imprópria: 1/x^2 de 1 a ∞")
    assert entrada_do_campo(janela_sem_tela, "Limite superior").get() == "∞"
    botao(janela_sem_tela, "Calcular").invoke()

    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == "1"
    assert erro_do_campo(janela_sem_tela, "Mensagens").opcoes["text"] == ""
    assert figuras[-1].axes[0].get_xlim() == (0.5, 11.0)
    assert "a área continua até +∞ →" in [
        texto.get_text() for texto in figuras[-1].axes[0].texts
    ]
    assert lista_historico(janela_sem_tela).linhas == ["∫ 1/x^2 dx, de 1 a ∞ = 1"]


def test_integral_impropria_divergente_mostra_mensagem_propria(janela_sem_tela):
    calcular(janela_sem_tela, "definida", "1/x", "1", "inf")

    assert (
        erro_do_campo(janela_sem_tela, "Mensagens").opcoes["text"]
        == "A integral diverge."
    )
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"
    assert lista_historico(janela_sem_tela).linhas == []


def test_infinito_na_expressao_aparece_no_campo_expressao(janela_sem_tela):
    calcular(janela_sem_tela, "definida", "x + oo", "0", "1")

    assert (
        "só pode ser usado nos limites"
        in (erro_do_campo(janela_sem_tela, "Expressão").opcoes["text"])
    )


def test_falha_grafica_preserva_resultado_mathtext_e_copia(
    janela_sem_tela, monkeypatch
):
    from matplotlib.figure import Figure

    from src.ui import painel_grafico, painel_resultado

    formulas = []
    figura = Figure()
    figura.add_subplot(111)
    monkeypatch.setattr(
        painel_resultado,
        "renderizar_formula",
        lambda _area, formula: formulas.append(formula) or WidgetFalso(),
    )
    monkeypatch.setattr(painel_grafico, "montar_figura", lambda *_: figura)
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda *_: (_ for _ in ()).throw(RuntimeError("canvas falhou")),
    )
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert formulas == [r"$\frac{x^{3}}{3} + C$"]
    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert janela_sem_tela.clipboard_get() == "x**3/3 + C"
    assert encontrar_nome(janela_sem_tela, "erro_faixa").opcoes["text"]
    assert not figura.axes


def test_editar_entrada_descarta_grafico_anterior(janela_sem_tela, monkeypatch):
    from src.ui import painel_grafico, painel_resultado

    criados = []

    def incorporar(_area, figura):
        widget = WidgetFalso()
        criados.append((figura, widget))
        return widget

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", incorporar)
    entrada = entrada_do_campo(janela_sem_tela, "Expressão")
    entrada.insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    figura, widget = criados[-1]

    entrada.insert(0, "x")

    assert widget.destruido
    assert not figura.axes


def test_recalculos_consecutivos_descartam_canvases_e_figuras_anteriores(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    graficos = []

    def incorporar(_area, figura):
        canvas = WidgetFalso()
        graficos.append((figura, canvas))
        return canvas

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", incorporar)
    entrada = entrada_do_campo(janela_sem_tela, "Expressão")
    entrada.insert(0, "x^2")

    for quantidade in range(1, 5):
        botao(janela_sem_tela, "Calcular").invoke()
        assert len(graficos) == quantidade
        assert all(
            getattr(canvas, "destruido", False) and not figura.axes
            for figura, canvas in graficos[:-1]
        )
        figura_atual, canvas_atual = graficos[-1]
        assert not getattr(canvas_atual, "destruido", False)
        assert figura_atual.axes

    entrada.insert(0, "x")
    assert all(canvas.destruido and not figura.axes for figura, canvas in graficos)


def test_falha_de_amostragem_nao_apaga_resultado(janela_sem_tela, monkeypatch):
    from src.ui import painel_resultado, tarefas

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        tarefas,
        "preparar_dados_grafico",
        lambda *_: (_ for _ in ()).throw(RuntimeError("amostragem falhou")),
    )
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert janela_sem_tela.clipboard_get() == "x**3/3 + C"
    assert encontrar_nome(janela_sem_tela, "erro_faixa").opcoes["text"]


def test_faixa_sem_dominio_real_preserva_resultado_e_copia(
    janela_sem_tela, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "ln(x)")
    botao(janela_sem_tela, "Calcular").invoke()
    texto = resultado_textual(janela_sem_tela).get("1.0", "end-1c")

    encontrar_nome(janela_sem_tela, "faixa_esquerda").insert(0, "-10")
    encontrar_nome(janela_sem_tela, "faixa_direita").insert(0, "-1")
    botao(janela_sem_tela, "Atualizar gráfico").invoke()
    botao(janela_sem_tela, "Copiar").invoke()

    assert encontrar_nome(janela_sem_tela, "erro_faixa").opcoes["text"]
    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == texto
    assert janela_sem_tela.clipboard_get() == texto


def test_falha_ao_desenhar_canvas_descarta_widget_e_figura(monkeypatch):
    from matplotlib.backends import backend_tkagg
    from matplotlib.figure import Figure

    from src.ui.painel_grafico import incorporar_grafico

    widgets = []

    class CanvasFalho:
        def __init__(self, _figura, master):
            self.widget = WidgetFalso(master)
            widgets.append(self.widget)

        def get_tk_widget(self):
            return self.widget

        def draw(self):
            raise RuntimeError("falha ao desenhar")

    from src.ui import painel_grafico

    monkeypatch.setattr(backend_tkagg, "FigureCanvasTkAgg", CanvasFalho)
    monkeypatch.setattr(painel_grafico.tk, "Frame", WidgetFalso)
    figura = Figure()
    figura.add_subplot(111)

    with pytest.raises(RuntimeError, match="falha ao desenhar"):
        incorporar_grafico(WidgetFalso(), figura)

    assert widgets[0].destruido
    assert not figura.axes


def test_falha_ao_criar_canvas_descarta_filho_parcial(monkeypatch):
    from matplotlib.backends import backend_tkagg
    from matplotlib.figure import Figure

    from src.ui import painel_grafico

    filhos = []

    class CanvasFalho:
        def __init__(self, _figura, master):
            filhos.append(WidgetFalso(master))
            raise RuntimeError("falha ao criar canvas")

    monkeypatch.setattr(backend_tkagg, "FigureCanvasTkAgg", CanvasFalho)
    monkeypatch.setattr(painel_grafico.tk, "Frame", WidgetFalso)
    figura = Figure()
    figura.add_subplot(111)

    with pytest.raises(RuntimeError, match="falha ao criar canvas"):
        painel_grafico.incorporar_grafico(WidgetFalso(), figura)

    assert filhos[0].destruido
    assert not figura.axes


def test_falha_ao_desenhar_mathtext_descarta_figura_e_widget(monkeypatch):
    from matplotlib import figure as modulo_figura
    from matplotlib.backends import backend_tkagg

    from src.ui import painel_resultado

    figuras = []
    recipientes = []
    figura_original = modulo_figura.Figure

    def criar_figura(*argumentos, **opcoes):
        figura = figura_original(*argumentos, **opcoes)
        figuras.append(figura)
        return figura

    class CanvasFalho:
        def __init__(self, _figura, master):
            self.widget = WidgetFalso(master)
            recipientes.append(master)

        def get_tk_widget(self):
            return self.widget

        def draw(self):
            raise RuntimeError("falha do MathText")

    monkeypatch.setattr(modulo_figura, "Figure", criar_figura)
    monkeypatch.setattr(backend_tkagg, "FigureCanvasTkAgg", CanvasFalho)
    monkeypatch.setattr(painel_resultado.tk, "Frame", WidgetFalso)

    with pytest.raises(RuntimeError, match="falha do MathText"):
        painel_resultado.renderizar_formula(WidgetFalso(), "$x$")

    assert recipientes[0].destruido
    assert not figuras[0].texts


def test_falha_ao_criar_recipiente_descarta_figuras(monkeypatch):
    from matplotlib import figure as modulo_figura

    from src.ui import painel_grafico, painel_resultado

    figuras = []
    figura_original = modulo_figura.Figure

    class FiguraRastreada(figura_original):
        def __init__(self, *argumentos, **opcoes):
            super().__init__(*argumentos, **opcoes)
            self.descartada = False
            figuras.append(self)

        def clear(self, *argumentos, **opcoes):
            super().clear(*argumentos, **opcoes)
            self.descartada = True

    def falhar_ao_criar_recipiente(*_argumentos, **_opcoes):
        raise RuntimeError("falha do contêiner")

    monkeypatch.setattr(modulo_figura, "Figure", FiguraRastreada)
    monkeypatch.setattr(painel_resultado.tk, "Frame", falhar_ao_criar_recipiente)

    with pytest.raises(RuntimeError, match="falha do contêiner"):
        painel_resultado.renderizar_formula(WidgetFalso(), "$x$")
    figura_grafico = figura_original()
    figura_grafico.add_subplot(111)
    with pytest.raises(RuntimeError, match="falha do contêiner"):
        painel_grafico.incorporar_grafico(WidgetFalso(), figura_grafico)

    assert figuras[0].descartada
    assert not figura_grafico.axes


def test_calculo_pendente_mostra_progresso_e_entrega_resultado(
    janela_controlada, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")

    botao(janela_controlada, "Calcular").invoke()

    assert estado_calculo(janela_controlada) == "Calculando..."
    assert resultado_textual(janela_controlada).get("1.0", "end-1c") == ""
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()

    assert texto_visivel(janela_controlada, "x**3/3 + C")
    assert estado_calculo(janela_controlada)
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    # Gráfico pronto; falta o passo a passo.
    assert estado_calculo(janela_controlada) == "Calculando..."
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()

    assert estado_calculo(janela_controlada) == ""
    botao(janela_controlada, "Copiar").invoke()
    assert janela_controlada.clipboard_get() == "x**3/3 + C"


def test_consulta_da_fila_ativa_somente_enquanto_ha_trabalho(janela_controlada):
    assert janela_controlada.agendados == []
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    assert janela_controlada.agendados == []

    botao(janela_controlada, "Calcular").invoke()
    assert len(janela_controlada.agendados) == 1
    assert estado_calculo(janela_controlada) == "Calculando..."

    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    assert len(janela_controlada.agendados) == 1

    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    assert len(janela_controlada.agendados) == 1

    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    assert janela_controlada.agendados == []
    assert estado_calculo(janela_controlada) == ""

    botao(janela_controlada, "Calcular").invoke()
    assert len(janela_controlada.agendados) == 1
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    assert janela_controlada.agendados == []


def test_fechar_com_consulta_ativa_cancela_agendamento(janela_controlada):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    assert len(janela_controlada.agendados) == 1

    janela_controlada.protocolos["WM_DELETE_WINDOW"]()

    assert janela_controlada.agendados == []
    assert janela_controlada.destruido


def test_edicao_cancela_consulta_de_tarefa_descartada(janela_controlada):
    entrada = entrada_do_campo(janela_controlada, "Expressão")
    entrada.insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    assert len(janela_controlada.agendados) == 1

    entrada.insert(0, "x")

    assert janela_controlada.agendados == []
    assert estado_calculo(janela_controlada) == ""

    botao(janela_controlada, "Calcular").invoke()
    assert len(janela_controlada.agendados) == 1


def test_edicao_descarta_resposta_de_calculo_em_andamento(janela_controlada):
    entrada = entrada_do_campo(janela_controlada, "Expressão")
    entrada.insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    tarefa_antiga = janela_controlada.despachante.tarefas.pop(0)

    entrada.insert(0, "x")
    janela_controlada.despachante.concluir(tarefa_antiga)
    janela_controlada.executar_agendado()

    assert estado_calculo(janela_controlada) == ""
    assert resultado_textual(janela_controlada).get("1.0", "end-1c") == ""
    assert botao(janela_controlada, "Copiar").opcoes["state"] == "disabled"


def test_erro_assincrono_preserva_entrada_e_remove_progresso(janela_controlada):
    entrada = entrada_do_campo(janela_controlada, "Expressão")
    entrada.insert(0, "x +")
    botao(janela_controlada, "Calcular").invoke()
    assert estado_calculo(janela_controlada)

    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()

    assert entrada.get() == "x +"
    assert erro_do_campo(janela_controlada, "Expressão").opcoes["text"]
    assert estado_calculo(janela_controlada) == ""


def test_troca_de_modo_invalida_calculo_pendente(janela_controlada):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    tarefa_antiga = janela_controlada.despachante.tarefas.pop(0)
    encontrar_texto(janela_controlada, "Definida").invoke()

    janela_controlada.despachante.concluir(tarefa_antiga)
    janela_controlada.executar_agendado()

    assert resultado_textual(janela_controlada).get("1.0", "end-1c") == ""
    assert estado_calculo(janela_controlada) == ""
    assert visivel(entrada_do_campo(janela_controlada, "Limite inferior"))


def test_requisicao_mais_recente_vence_conclusao_fora_de_ordem(
    janela_controlada, monkeypatch
):
    from src.ui import painel_grafico, painel_resultado

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    entrada = entrada_do_campo(janela_controlada, "Expressão")
    entrada.insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    antiga = janela_controlada.despachante.tarefas.pop(0)
    entrada.insert(0, "x")
    botao(janela_controlada, "Calcular").invoke()

    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.concluir(antiga)
    janela_controlada.executar_agendado()

    assert texto_visivel(janela_controlada, "x**2/2 + C")
    assert not texto_visivel(janela_controlada, "x**3/3 + C")
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    assert estado_calculo(janela_controlada) == ""


def test_faixa_descarta_grafico_antigo_sem_recalcular(janela_controlada, monkeypatch):
    from src.ui import painel_grafico, painel_resultado

    figuras = []
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda _area, figura: figuras.append(figura) or WidgetFalso(),
    )
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    resultado_original = resultado_textual(janela_controlada).get("1.0", "end-1c")

    encontrar_nome(janela_controlada, "faixa_esquerda").insert(0, "-2")
    botao(janela_controlada, "Atualizar gráfico").invoke()
    antiga = janela_controlada.despachante.tarefas.pop(0)
    encontrar_nome(janela_controlada, "faixa_direita").insert(0, "2")
    botao(janela_controlada, "Atualizar gráfico").invoke()
    janela_controlada.despachante.concluir(antiga)
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()

    assert len(figuras) == 2
    assert figuras[-1].axes[0].get_xlim() == (-2, 2)
    assert (
        resultado_textual(janela_controlada).get("1.0", "end-1c") == resultado_original
    )
    assert estado_calculo(janela_controlada) == ""


def test_fechar_durante_calculo_descarta_saida_e_recursos(
    janela_controlada, monkeypatch
):
    from matplotlib.figure import Figure

    from src.ui import painel_grafico, painel_resultado

    formulas = []
    graficos = []

    def renderizar(*_argumentos):
        widget = WidgetFalso()
        figura = Figure()
        figura.add_subplot(111)
        widget._figura_resultado = figura
        formulas.append((widget, figura))
        return widget

    def incorporar(_area, figura):
        widget = WidgetFalso()
        graficos.append((widget, figura))
        return widget

    monkeypatch.setattr(painel_resultado, "renderizar_formula", renderizar)
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", incorporar)
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    botao(janela_controlada, "Calcular").invoke()
    tarefa_em_andamento = janela_controlada.despachante.tarefas.pop(0)

    janela_controlada.protocolos["WM_DELETE_WINDOW"]()
    janela_controlada.despachante.concluir(tarefa_em_andamento)

    assert janela_controlada.destruido
    assert janela_controlada.agendados == []
    assert janela_controlada.despachante.encerrado
    assert all(
        widget.destruido and not figura.axes for widget, figura in formulas + graficos
    )


def test_despachante_descarta_trabalhos_pendentes_obsoletos():
    from src.ui.despachante import Despachante

    iniciados = Queue()
    liberar = Event()
    despachante = Despachante()

    def tarefa(identificador):
        iniciados.put(identificador)
        if identificador in (1, 2):
            assert liberar.wait(timeout=10)
        return identificador

    try:
        despachante.enviar("calculo", tarefa, (1,))
        assert iniciados.get(timeout=10) == 1
        despachante.enviar("calculo", tarefa, (2,))
        assert iniciados.get(timeout=10) == 2
        for identificador in (3, 4, 5):
            despachante.enviar("calculo", tarefa, (identificador,))
        liberar.set()

        assert iniciados.get(timeout=10) == 5
        respostas = [despachante.respostas.get(timeout=10) for _ in range(3)]
        assert all(erro is None for _tipo, _id, _resposta, erro in respostas)
        assert despachante.atual("calculo", 5)
        assert iniciados.empty()
    finally:
        liberar.set()
        despachante.fechar()


@pytest.mark.parametrize("tipo", ["calculo", "grafico"])
def test_despachante_invalida_resposta_de_trabalho_em_execucao(tipo):
    from src.ui.despachante import Despachante

    iniciou = Event()
    liberar = Event()
    despachante = Despachante()
    assert not despachante.tem_trabalho()

    def tarefa():
        iniciou.set()
        assert liberar.wait(timeout=10)
        return "resultado antigo"

    try:
        identificador = despachante.enviar(tipo, tarefa, ())
        assert iniciou.wait(timeout=10)
        assert despachante.tem_trabalho()
        despachante.invalidar(tipo)
        liberar.set()

        resposta = despachante.respostas.get(timeout=10)
        assert resposta == (tipo, identificador, "resultado antigo", None)
        assert not despachante.atual(tipo, identificador)
    finally:
        liberar.set()
        despachante.fechar()


def test_worker_real_nao_acessa_tk_e_eventos_continuam(monkeypatch, tmp_path):
    from src.ui import painel_grafico, painel_resultado

    identificador_principal = get_ident()
    obter_variavel = VariavelFalsa.get
    configurar_widget = WidgetFalso.config

    def obter_na_thread_principal(variavel):
        assert get_ident() == identificador_principal
        return obter_variavel(variavel)

    def configurar_na_thread_principal(widget, **opcoes):
        assert get_ident() == identificador_principal
        return configurar_widget(widget, **opcoes)

    monkeypatch.setattr(VariavelFalsa, "get", obter_na_thread_principal)
    monkeypatch.setattr(WidgetFalso, "config", configurar_na_thread_principal)
    raiz = janela_com_processo(monkeypatch)
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    try:
        entrada_do_campo(raiz, "Expressão").insert(0, f"espera:{tmp_path}")
        botao(raiz, "Calcular").invoke()
        assert aguardar(lambda: pids_iniciados(tmp_path))
        raiz.executar_agendado()
        assert estado_calculo(raiz) == "Calculando..."
        (tmp_path / "liberar").touch()
        assert processar_ate(raiz, lambda: texto_visivel(raiz, "x**3/3 + C"))
    finally:
        raiz.protocolos["WM_DELETE_WINDOW"]()


def test_falha_grafica_assincrona_preserva_resultado_e_copia(
    janela_controlada, monkeypatch
):
    from src.ui import painel_resultado, tarefas

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        tarefas,
        "preparar_dados_grafico",
        lambda *_: (_ for _ in ()).throw(ValueError("faixa sem domínio real")),
    )
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    botao(janela_controlada, "Copiar").invoke()

    assert resultado_textual(janela_controlada).get("1.0", "end-1c") == "x**3/3 + C"
    assert janela_controlada.clipboard_get() == "x**3/3 + C"
    assert (
        "faixa sem domínio real"
        in encontrar_nome(janela_controlada, "erro_faixa").opcoes["text"]
    )
    assert estado_calculo(janela_controlada) == ""


def test_fechar_descarta_figuras_ainda_visiveis(janela_controlada, monkeypatch):
    from matplotlib.figure import Figure

    from src.ui import painel_grafico, painel_resultado

    recursos = []

    def renderizar(*_argumentos):
        widget = WidgetFalso()
        figura = Figure()
        figura.add_subplot(111)
        widget._figura_resultado = figura
        recursos.append((widget, figura))
        return widget

    def incorporar(_area, figura):
        widget = WidgetFalso()
        recursos.append((widget, figura))
        return widget

    monkeypatch.setattr(painel_resultado, "renderizar_formula", renderizar)
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", incorporar)
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    assert all(figura.axes for _widget, figura in recursos)

    janela_controlada.protocolos["WM_DELETE_WINDOW"]()

    assert all(widget.destruido and not figura.axes for widget, figura in recursos)
    assert janela_controlada.agendados == []


def apertar_enter(entrada, tecla="<Return>"):
    entrada.opcoes["ligacoes"][tecla](SimpleNamespace(widget=entrada))
    raiz = entrada
    while raiz.parent is not None:
        raiz = raiz.parent
    raiz.executar_agendado()


def menu_exemplos(raiz):
    return next(
        opcoes["menu"]
        for tipo, opcoes in raiz.opcoes["menu"].itens
        if tipo == "cascade" and opcoes["label"] == "Exemplos"
    )


def escolher_exemplo(raiz, rotulo):
    next(
        opcoes
        for tipo, opcoes in menu_exemplos(raiz).itens
        if tipo == "command" and opcoes["label"] == rotulo
    )["command"]()


@pytest.mark.parametrize("tecla", ["<Return>", "<KP_Enter>"])
@pytest.mark.parametrize("campo", ["Expressão", "Limite inferior", "Limite superior"])
def test_enter_em_qualquer_campo_calcula(
    janela_sem_tela, renderizacao_falha, campo, tecla
):
    encontrar_texto(janela_sem_tela, "Definida").invoke()
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, "0")
    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, "2")

    apertar_enter(entrada_do_campo(janela_sem_tela, campo), tecla)

    assert texto_visivel(janela_sem_tela, "8/3 ≈ 2,6667")
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "normal"


def test_enter_mostra_erro_como_o_botao_calcular(janela_sem_tela):
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^^2")

    apertar_enter(entrada_do_campo(janela_sem_tela, "Expressão"))

    assert "Expressão" in erro_do_campo(janela_sem_tela, "Expressão").opcoes["text"]


def test_preencher_substitui_tipo_expressao_e_limites(janela_sem_tela):
    from src.ui.formulario import Formulario

    raiz = RaizFalsa()
    raiz.visivel = True
    conteudo = WidgetFalso(raiz)
    conteudo.visivel = True
    formulario = Formulario(conteudo, raiz)

    formulario.preencher("definida", "sen(x)", "0", "pi")

    assert formulario.entradas() == ("definida", "sen(x)", "0", "pi")
    assert visivel(entrada_do_campo(raiz, "Limite inferior"))
    assert visivel(entrada_do_campo(raiz, "Limite superior"))
    assert entrada_do_campo(raiz, "Limite superior").get() == "pi"

    formulario.preencher("indefinida", "x^2")

    assert formulario.entradas() == ("indefinida", "x^2", "", "")
    assert not visivel(entrada_do_campo(raiz, "Limite inferior"))
    assert not visivel(entrada_do_campo(raiz, "Limite superior"))


def test_menu_exemplos_lista_todos_os_exemplos(janela_sem_tela):
    from src.ui.exemplos import EXEMPLOS

    itens = menu_exemplos(janela_sem_tela).itens
    rotulos = [opcoes["label"] for tipo, opcoes in itens if tipo == "command"]

    assert rotulos == [exemplo.rotulo for exemplo in EXEMPLOS]
    assert [tipo for tipo, _opcoes in itens].count("separator") == 1


def test_exemplo_definido_preenche_formulario_sem_calcular(
    janela_sem_tela, renderizacao_falha
):
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()
    assert texto_visivel(janela_sem_tela, "x**3/3 + C")

    escolher_exemplo(janela_sem_tela, "Definida: sen(x) de 0 a pi")

    assert encontrar_texto(janela_sem_tela, "Definida").opcoes["variable"].get() == (
        "definida"
    )
    assert entrada_do_campo(janela_sem_tela, "Expressão").get() == "sen(x)"
    assert entrada_do_campo(janela_sem_tela, "Limite inferior").get() == "0"
    assert entrada_do_campo(janela_sem_tela, "Limite superior").get() == "pi"
    assert visivel(entrada_do_campo(janela_sem_tela, "Limite inferior"))
    assert not visivel(encontrar_nome(janela_sem_tela, "faixa_esquerda"))
    assert not texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == ""
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"
    assert janela_sem_tela.despachante.tarefas == []
    assert janela_sem_tela.despachante.respostas.empty()
    assert estado_calculo(janela_sem_tela) == ""

    botao(janela_sem_tela, "Calcular").invoke()
    assert texto_visivel(janela_sem_tela, "2")


def test_exemplo_indefinido_esconde_limites_e_mostra_faixa(janela_sem_tela):
    escolher_exemplo(janela_sem_tela, "Definida: x^2 de 0 a 2")
    escolher_exemplo(janela_sem_tela, "Indefinida: x*ln(x)")

    assert encontrar_texto(janela_sem_tela, "Indefinida").opcoes["variable"].get() == (
        "indefinida"
    )
    assert entrada_do_campo(janela_sem_tela, "Expressão").get() == "x*ln(x)"
    assert entrada_do_campo(janela_sem_tela, "Limite inferior").get() == ""
    assert not visivel(entrada_do_campo(janela_sem_tela, "Limite inferior"))
    assert visivel(encontrar_nome(janela_sem_tela, "faixa_esquerda"))
    assert janela_sem_tela.despachante.tarefas == []
    assert janela_sem_tela.despachante.respostas.empty()


# --- Prévia da expressão ---


@pytest.fixture
def previas_desenhadas(monkeypatch):
    from src.ui import painel_resultado

    desenhadas = []

    def renderizar(area, formula, linha=1):
        widget = WidgetFalso(area)
        widget.visivel = True
        widget.formula = formula
        widget.linha = linha
        desenhadas.append(widget)
        return widget

    monkeypatch.setattr(painel_resultado, "renderizar_formula", renderizar)
    return desenhadas


def previa_atual(raiz):
    area = encontrar_nome(raiz, "previa_expressao")
    return [
        filho.formula
        for filho in area.filhos
        if hasattr(filho, "formula") and not getattr(filho, "destruido", False)
    ]


def test_previa_espera_o_fim_da_digitacao(janela_sem_tela, previas_desenhadas):
    entrada = entrada_do_campo(janela_sem_tela, "Expressão")
    for texto in ("x", "x^", "x^2"):
        entrada.insert(0, texto)

    assert len(janela_sem_tela.previas) == 1
    assert previas_desenhadas == []

    janela_sem_tela.executar_previa()

    assert previa_atual(janela_sem_tela) == ["$x^{2}$"]
    assert [widget.linha for widget in previas_desenhadas] == [0]
    assert janela_sem_tela.previas == []


def test_previa_invalida_fica_vazia_sem_mensagem_de_erro(
    janela_sem_tela, previas_desenhadas
):
    entrada = entrada_do_campo(janela_sem_tela, "Expressão")
    entrada.insert(0, "x^2")
    janela_sem_tela.executar_previa()
    assert previa_atual(janela_sem_tela) == ["$x^{2}$"]

    for texto in ("sen(x", "x^^2", ""):
        entrada.insert(0, texto)
        janela_sem_tela.executar_previa()

        assert previa_atual(janela_sem_tela) == []
        assert erro_do_campo(janela_sem_tela, "Expressão").opcoes["text"] == ""
        assert erro_do_campo(janela_sem_tela, "Mensagens").opcoes["text"] == ""
    assert previas_desenhadas[0].destruido


def test_previa_nao_altera_o_resultado_do_calculo(janela_sem_tela, previas_desenhadas):
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    janela_sem_tela.executar_previa()
    botao(janela_sem_tela, "Calcular").invoke()

    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert previa_atual(janela_sem_tela) == ["$x^{2}$"]
    assert janela_sem_tela.previas == []


def test_exemplo_do_menu_atualiza_a_previa(janela_sem_tela, previas_desenhadas):
    escolher_exemplo(janela_sem_tela, "Definida: sen(x) de 0 a pi")

    assert len(janela_sem_tela.previas) == 1
    janela_sem_tela.executar_previa()

    assert previa_atual(janela_sem_tela) == [r"$\sin{\left(x \right)}$"]
    assert janela_sem_tela.despachante.tarefas == []


def test_fechar_cancela_previa_pendente_e_descarta_figura(
    janela_sem_tela, previas_desenhadas
):
    entrada = entrada_do_campo(janela_sem_tela, "Expressão")
    entrada.insert(0, "x^2")
    janela_sem_tela.executar_previa()
    entrada.insert(0, "x^3")
    assert len(janela_sem_tela.previas) == 1

    janela_sem_tela.protocolos["WM_DELETE_WINDOW"]()

    assert janela_sem_tela.previas == []
    assert previas_desenhadas[0].destruido
    assert janela_sem_tela.destruido


# --- Cálculo em processo separado: cancelar, tempo esgotado e novo cálculo ---

TEMPO_LIMITE_TESTE = 1.0
TEMPO_LIMITE_FOLGADO = 60.0


def tarefa_de_teste(tipo, expressao, inferior, superior):
    """Roda no processo de cálculo no lugar de ``calcular_tarefa``.

    ``lento:<pasta>`` simula um cálculo que nunca termina e ocupa a CPU;
    ``espera:<pasta>`` espera o arquivo ``liberar`` e então calcula ``x^2``.
    Nos dois casos, o PID do processo é registrado na pasta.
    """
    from src.ui.tarefas import calcular_tarefa

    modo, _, pasta = expressao.partition(":")
    if modo in ("lento", "espera"):
        pasta = Path(pasta)
        (pasta / f"{os.getpid()}.pid").touch()
        while modo == "lento" or not (pasta / "liberar").exists():
            if modo == "espera":
                time.sleep(0.01)
        expressao = "x^2"
    return calcular_tarefa(tipo, expressao, inferior, superior)


def pid_do_processo(_argumento):
    return os.getpid()


def aguardar(condicao, limite=30):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        if condicao():
            return True
        time.sleep(0.02)
    return False


def pids_iniciados(pasta):
    return [int(arquivo.stem) for arquivo in sorted(pasta.glob("*.pid"))]


def processo_ativo(pid):
    return pid in {filho.pid for filho in multiprocessing.active_children()}


def processar_ate(raiz, condicao, limite=30):
    def verificar():
        raiz.executar_agendado()
        return condicao()

    return aguardar(verificar, limite)


def janela_com_processo(monkeypatch, tempo_limite=TEMPO_LIMITE_FOLGADO):
    from src.ui import controlador
    from src.ui.despachante import Despachante

    class DespachanteReal(Despachante):
        instancia = None

        def __init__(self):
            super().__init__(tempo_limite=tempo_limite)
            type(self).instancia = self

    monkeypatch.setattr(controlador, "calcular_tarefa", tarefa_de_teste)
    return montar_janela_falsa(monkeypatch, DespachanteReal)


@pytest.fixture
def janela_real(monkeypatch):
    from src.ui import painel_grafico, painel_resultado

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(painel_grafico, "incorporar_grafico", lambda *_: WidgetFalso())
    raiz = janela_com_processo(monkeypatch)
    yield raiz
    if not getattr(raiz, "destruido", False):
        raiz.protocolos["WM_DELETE_WINDOW"]()


def test_tempo_limite_fica_numa_constante_unica():
    from src.ui import despachante

    assert despachante.TEMPO_LIMITE_CALCULO == 10
    assert despachante.Despachante.__init__.__defaults__ == (
        despachante.TEMPO_LIMITE_CALCULO,
    )
    assert despachante.mensagem_tempo_esgotado(10.0) == (
        "Tempo esgotado: o cálculo passou de 10 s e foi interrompido."
    )
    assert "0,5 s" in despachante.mensagem_tempo_esgotado(0.5)


def test_cancelar_habilitado_somente_durante_o_calculo(janela_controlada):
    cancelar = botao(janela_controlada, "Cancelar")
    assert cancelar.opcoes["state"] == "disabled"
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")

    botao(janela_controlada, "Calcular").invoke()
    assert cancelar.opcoes["state"] == "normal"

    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()
    # O resultado chegou, mas o passo a passo ainda está em cálculo.
    assert cancelar.opcoes["state"] == "normal"

    while janela_controlada.despachante.tarefas:
        janela_controlada.despachante.executar_proxima()
        janela_controlada.executar_agendado()
    assert cancelar.opcoes["state"] == "disabled"


def test_cancelar_descarta_resposta_e_mostra_mensagem(janela_controlada):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    tarefa = janela_controlada.despachante.tarefas.pop(0)

    botao(janela_controlada, "Cancelar").invoke()
    janela_controlada.despachante.concluir(tarefa)
    janela_controlada.executar_agendado()

    assert erro_do_campo(janela_controlada, "Mensagens").opcoes["text"] == (
        "Cálculo cancelado."
    )
    assert estado_calculo(janela_controlada) == ""
    assert resultado_textual(janela_controlada).get("1.0", "end-1c") == ""
    assert botao(janela_controlada, "Cancelar").opcoes["state"] == "disabled"
    assert botao(janela_controlada, "Copiar").opcoes["state"] == "disabled"
    assert janela_controlada.agendados == []


def test_calculo_envia_tarefa_para_processo_separado(janela_controlada):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    enviados = []
    original = janela_controlada.despachante.enviar
    janela_controlada.despachante.enviar = lambda *args, **opcoes: (
        enviados.append(opcoes) or original(*args, **opcoes)
    )

    botao(janela_controlada, "Calcular").invoke()

    assert enviados[0]["em_processo"] is True


def test_cancelar_encerra_o_processo_e_permite_novo_calculo(janela_real, tmp_path):
    entrada = entrada_do_campo(janela_real, "Expressão")
    entrada.insert(0, f"lento:{tmp_path}")
    botao(janela_real, "Calcular").invoke()
    assert aguardar(lambda: pids_iniciados(tmp_path))
    (pid,) = pids_iniciados(tmp_path)
    assert processo_ativo(pid)
    assert botao(janela_real, "Cancelar").opcoes["state"] == "normal"

    botao(janela_real, "Cancelar").invoke()

    assert erro_do_campo(janela_real, "Mensagens").opcoes["text"] == (
        "Cálculo cancelado."
    )
    assert estado_calculo(janela_real) == ""
    assert botao(janela_real, "Cancelar").opcoes["state"] == "disabled"
    assert aguardar(lambda: not processo_ativo(pid))

    entrada.insert(0, "x^2")
    botao(janela_real, "Calcular").invoke()
    assert processar_ate(janela_real, lambda: texto_visivel(janela_real, "x**3/3 + C"))
    assert erro_do_campo(janela_real, "Mensagens").opcoes["text"] == ""


def test_tempo_esgotado_encerra_o_processo_e_avisa(monkeypatch, tmp_path):
    raiz = janela_com_processo(monkeypatch, tempo_limite=TEMPO_LIMITE_TESTE)
    try:
        entrada_do_campo(raiz, "Expressão").insert(0, f"lento:{tmp_path}")
        inicio = time.monotonic()
        botao(raiz, "Calcular").invoke()

        assert processar_ate(raiz, lambda: estado_calculo(raiz) == "")
        assert time.monotonic() - inicio >= TEMPO_LIMITE_TESTE
        assert erro_do_campo(raiz, "Mensagens").opcoes["text"] == (
            "Tempo esgotado: o cálculo passou de 1 s e foi interrompido."
        )
        assert botao(raiz, "Cancelar").opcoes["state"] == "disabled"
        assert botao(raiz, "Copiar").opcoes["state"] == "disabled"
        assert aguardar(
            lambda: not any(processo_ativo(pid) for pid in pids_iniciados(tmp_path))
        )
    finally:
        raiz.protocolos["WM_DELETE_WINDOW"]()


def test_novo_calculo_durante_outro_encerra_o_anterior(janela_real, tmp_path):
    entrada = entrada_do_campo(janela_real, "Expressão")
    entrada.insert(0, f"lento:{tmp_path}")
    botao(janela_real, "Calcular").invoke()
    assert aguardar(lambda: pids_iniciados(tmp_path))
    (antigo,) = pids_iniciados(tmp_path)

    botao(janela_real, "Calcular").invoke()

    assert aguardar(lambda: len(pids_iniciados(tmp_path)) == 2)
    (novo,) = set(pids_iniciados(tmp_path)) - {antigo}
    assert aguardar(lambda: not processo_ativo(antigo))
    assert processo_ativo(novo)
    assert estado_calculo(janela_real) == "Calculando..."
    assert erro_do_campo(janela_real, "Mensagens").opcoes["text"] == ""

    entrada.insert(0, "x^2")
    botao(janela_real, "Calcular").invoke()

    assert processar_ate(janela_real, lambda: texto_visivel(janela_real, "x**3/3 + C"))
    assert aguardar(lambda: not processo_ativo(novo))
    assert processar_ate(janela_real, lambda: estado_calculo(janela_real) == "")


@pytest.mark.parametrize("acao", ["limpar", "exemplo", "enter", "fechar"])
def test_limpar_saida_ou_fechar_encerra_processo_em_andamento(
    janela_real, tmp_path, acao
):
    entrada = entrada_do_campo(janela_real, "Expressão")
    entrada.insert(0, f"lento:{tmp_path}")
    botao(janela_real, "Calcular").invoke()
    assert aguardar(lambda: pids_iniciados(tmp_path))
    (pid,) = pids_iniciados(tmp_path)

    if acao in ("limpar", "exemplo"):
        if acao == "limpar":
            entrada.insert(0, "x")
        else:
            escolher_exemplo(janela_real, "Indefinida: x*ln(x)")
        assert botao(janela_real, "Cancelar").opcoes["state"] == "disabled"
        assert estado_calculo(janela_real) == ""
    elif acao == "enter":
        apertar_enter(entrada)
        assert aguardar(lambda: len(pids_iniciados(tmp_path)) == 2)
        assert botao(janela_real, "Cancelar").opcoes["state"] == "normal"
    else:
        janela_real.protocolos["WM_DELETE_WINDOW"]()
        assert janela_real.destruido

    assert aguardar(lambda: not processo_ativo(pid))


def test_processo_de_calculo_e_reaproveitado_e_fechado_ao_sair():
    from src.ui.despachante import Despachante

    despachante = Despachante(tempo_limite=TEMPO_LIMITE_FOLGADO)
    try:
        despachante.enviar("calculo", pid_do_processo, (1,), em_processo=True)
        primeira = despachante.respostas.get(timeout=30)
        despachante.enviar("calculo", pid_do_processo, (2,), em_processo=True)
        segunda = despachante.respostas.get(timeout=30)
    finally:
        despachante.fechar()

    pid = primeira[2]
    assert pid != os.getpid()
    assert segunda[2] == pid
    assert aguardar(lambda: not processo_ativo(pid))


@pytest.mark.parametrize(
    ("argumentos", "resultado", "inferior"),
    [
        (("indefinida", "sen(x)*x", "", ""), "-x*cos(x) + sin(x)", None),
        (("definida", "1/raiz(x)", "0", "1"), "2", "0"),
    ],
)
def test_entrada_e_resultado_do_calculo_passam_por_pickle(
    argumentos, resultado, inferior
):
    import sympy as sp

    from src.ui.despachante import Despachante
    from src.ui.interface import ResultadoIntegral
    from src.ui.tarefas import calcular_tarefa

    local = calcular_tarefa(*argumentos)
    assert pickle.loads(pickle.dumps(argumentos)) == argumentos
    assert pickle.loads(pickle.dumps(local)) == local

    despachante = Despachante(tempo_limite=TEMPO_LIMITE_FOLGADO)
    try:
        despachante.enviar("calculo", calcular_tarefa, argumentos, em_processo=True)
        _tipo, _id, resposta, erro = despachante.respostas.get(timeout=30)
    finally:
        despachante.fechar()

    assert erro is None
    assert resposta == local
    assert isinstance(resposta[0], ResultadoIntegral)
    assert resposta[0].resultado == sp.sympify(resultado)
    assert resposta[0].limite_inferior == (
        None if inferior is None else sp.sympify(inferior)
    )


def test_valor_numerico_e_calculado_no_processo_de_calculo():
    from src.ui.despachante import Despachante
    from src.ui.tarefas import calcular_tarefa

    argumentos = ("definida", "x^x", "0", "1")
    despachante = Despachante(tempo_limite=TEMPO_LIMITE_FOLGADO)
    try:
        despachante.enviar("calculo", calcular_tarefa, argumentos, em_processo=True)
        _tipo, _id, resposta, erro = despachante.respostas.get(timeout=30)
    finally:
        despachante.fechar()

    assert erro is None
    resultado, texto, formula = resposta
    assert resultado.numerico
    assert texto == "≈ 0,78343"
    assert formula == r"$\approx 0{,}78343$"


def test_erro_do_processo_mantem_mensagem_e_campo():
    from src.ui.despachante import Despachante
    from src.ui.tarefas import calcular_tarefa

    despachante = Despachante(tempo_limite=TEMPO_LIMITE_FOLGADO)
    try:
        despachante.enviar(
            "calculo", calcular_tarefa, ("definida", "x", "1+", "2"), em_processo=True
        )
        _tipo, _id, resposta, erro = despachante.respostas.get(timeout=30)
    finally:
        despachante.fechar()

    mensagem, campo = erro
    assert resposta is None
    assert "Limite inválido" in mensagem
    assert campo is not None


# --- Histórico dos cálculos da sessão ---


def lista_historico(raiz):
    return encontrar_nome(raiz, "lista_historico")


def calcular(raiz, tipo, expressao, inferior="", superior=""):
    encontrar_texto(raiz, tipo.capitalize()).invoke()
    entrada_do_campo(raiz, "Expressão").insert(0, expressao)
    entrada_do_campo(raiz, "Limite inferior").insert(0, inferior)
    entrada_do_campo(raiz, "Limite superior").insert(0, superior)
    botao(raiz, "Calcular").invoke()


def test_historico_fica_a_direita_e_comeca_vazio(janela_sem_tela):
    lista = lista_historico(janela_sem_tela)

    assert lista.linhas == []
    assert visivel(lista)
    assert visivel(botao(janela_sem_tela, "Limpar histórico"))


def test_calculo_bem_sucedido_entra_no_historico(janela_sem_tela, renderizacao_falha):
    calcular(janela_sem_tela, "indefinida", "x^2")
    calcular(janela_sem_tela, "definida", "x^2", "0", "2")

    assert lista_historico(janela_sem_tela).linhas == [
        "∫ x^2 dx, de 0 a 2 = 8/3 ≈ 2,6667",
        "∫ x^2 dx = x**3/3 + C",
    ]


def test_repetir_o_calculo_nao_duplica_o_item(janela_sem_tela, renderizacao_falha):
    calcular(janela_sem_tela, "indefinida", "x^2")
    botao(janela_sem_tela, "Calcular").invoke()

    assert lista_historico(janela_sem_tela).linhas == ["∫ x^2 dx = x**3/3 + C"]


def test_erro_nao_entra_no_historico(janela_sem_tela):
    calcular(janela_sem_tela, "indefinida", "x^^2")
    calcular(janela_sem_tela, "definida", "x", "1+", "2")

    assert erro_do_campo(janela_sem_tela, "Limite inferior").opcoes["text"]
    assert lista_historico(janela_sem_tela).linhas == []


def test_cancelamento_nao_entra_no_historico(janela_controlada):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    tarefa = janela_controlada.despachante.tarefas.pop(0)

    botao(janela_controlada, "Cancelar").invoke()
    janela_controlada.despachante.concluir(tarefa)
    janela_controlada.executar_agendado()

    assert lista_historico(janela_controlada).linhas == []


def test_tempo_esgotado_nao_entra_no_historico(janela_controlada):
    from src.ui.despachante import mensagem_tempo_esgotado

    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    tipo, identificador, _operacao, _argumentos = (
        janela_controlada.despachante.tarefas.pop(0)
    )
    # Mesma resposta que o despachante real devolve quando o tempo acaba.
    erro = (mensagem_tempo_esgotado(10.0), None)
    janela_controlada.despachante.respostas.put((tipo, identificador, None, erro))
    janela_controlada.executar_agendado()

    assert (
        "Tempo esgotado" in erro_do_campo(janela_controlada, "Mensagens").opcoes["text"]
    )
    assert lista_historico(janela_controlada).linhas == []


def test_clicar_no_historico_preenche_sem_calcular(janela_sem_tela, renderizacao_falha):
    calcular(janela_sem_tela, "definida", "sen(x)", "0", "pi")
    calcular(janela_sem_tela, "indefinida", "x^2")
    assert texto_visivel(janela_sem_tela, "x**3/3 + C")

    lista_historico(janela_sem_tela).clicar(1)

    assert encontrar_texto(janela_sem_tela, "Definida").opcoes["variable"].get() == (
        "definida"
    )
    assert entrada_do_campo(janela_sem_tela, "Expressão").get() == "sen(x)"
    assert entrada_do_campo(janela_sem_tela, "Limite inferior").get() == "0"
    assert entrada_do_campo(janela_sem_tela, "Limite superior").get() == "pi"
    assert visivel(entrada_do_campo(janela_sem_tela, "Limite inferior"))
    assert not visivel(encontrar_nome(janela_sem_tela, "faixa_esquerda"))
    assert not texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert resultado_textual(janela_sem_tela).get("1.0", "end-1c") == ""
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "disabled"
    assert janela_sem_tela.despachante.tarefas == []
    assert janela_sem_tela.despachante.respostas.empty()
    assert estado_calculo(janela_sem_tela) == ""
    assert len(lista_historico(janela_sem_tela).linhas) == 2

    botao(janela_sem_tela, "Calcular").invoke()
    assert texto_visivel(janela_sem_tela, "2")


def test_clicar_em_item_indefinido_esconde_limites(janela_sem_tela, renderizacao_falha):
    calcular(janela_sem_tela, "indefinida", "x^2")
    calcular(janela_sem_tela, "definida", "x^2", "0", "2")

    lista_historico(janela_sem_tela).clicar(1)

    assert encontrar_texto(janela_sem_tela, "Indefinida").opcoes["variable"].get() == (
        "indefinida"
    )
    assert entrada_do_campo(janela_sem_tela, "Expressão").get() == "x^2"
    assert entrada_do_campo(janela_sem_tela, "Limite inferior").get() == ""
    assert not visivel(entrada_do_campo(janela_sem_tela, "Limite inferior"))
    assert visivel(encontrar_nome(janela_sem_tela, "faixa_esquerda"))


def test_selecao_vazia_nao_altera_formulario(janela_sem_tela, renderizacao_falha):
    calcular(janela_sem_tela, "indefinida", "x^2")
    lista = lista_historico(janela_sem_tela)
    lista.selecao = ()

    lista.opcoes["ligacoes"]["<<ListboxSelect>>"](SimpleNamespace(widget=lista))

    assert texto_visivel(janela_sem_tela, "x**3/3 + C")


def test_limpar_historico_esvazia_a_lista(janela_sem_tela, renderizacao_falha):
    calcular(janela_sem_tela, "indefinida", "x^2")
    calcular(janela_sem_tela, "indefinida", "sen(x)")

    botao(janela_sem_tela, "Limpar histórico").invoke()

    assert lista_historico(janela_sem_tela).linhas == []
    assert texto_visivel(janela_sem_tela, "-cos(x) + C")


def menu_da_barra(raiz, rotulo):
    return next(
        opcoes["menu"]
        for tipo, opcoes in raiz.opcoes["menu"].itens
        if tipo == "cascade" and opcoes["label"] == rotulo
    )


def escolher_ajuda(raiz, rotulo):
    next(
        opcoes
        for tipo, opcoes in menu_da_barra(raiz, "Ajuda").itens
        if tipo == "command" and opcoes["label"] == rotulo
    )["command"]()


def dialogos_abertos(raiz):
    return [
        widget
        for widget in raiz.filhos
        if isinstance(widget, ToplevelFalsa) and not widget.destruido
    ]


def test_menu_ajuda_vem_depois_de_exemplos_com_dois_itens(janela_sem_tela):
    cascatas = [
        opcoes["label"]
        for tipo, opcoes in janela_sem_tela.opcoes["menu"].itens
        if tipo == "cascade"
    ]
    itens = menu_da_barra(janela_sem_tela, "Ajuda").itens

    assert cascatas == ["Exemplos", "Ajuda"]
    assert [(tipo, opcoes["label"]) for tipo, opcoes in itens] == [
        ("command", "Como escrever expressões"),
        ("command", "Sobre"),
    ]


def test_ajuda_abre_janela_modal_com_o_dicionario(janela_sem_tela):
    from src.ui.ajuda import texto_ajuda

    escolher_ajuda(janela_sem_tela, "Como escrever expressões")

    [dialogo] = dialogos_abertos(janela_sem_tela)
    texto = encontrar_nome(dialogo, "texto_ajuda")
    assert dialogo.titulo == "Como escrever expressões"
    assert dialogo.mestre is janela_sem_tela
    assert dialogo.com_grab
    assert texto.get("1.0", "end-1c") == texto_ajuda()
    assert texto.opcoes["state"] == "disabled"


def test_sobre_mostra_nome_versao_licenca_e_repositorio(janela_sem_tela):
    from src import __version__

    escolher_ajuda(janela_sem_tela, "Sobre")

    [dialogo] = dialogos_abertos(janela_sem_tela)
    assert dialogo.titulo == "Sobre"
    assert dialogo.com_grab
    assert texto_visivel(dialogo, "Calculadora de integrais")
    assert encontrar_nome(dialogo, "versao").opcoes["text"] == f"Versão {__version__}"
    assert texto_visivel(dialogo, "Licença MIT")
    link = encontrar_nome(dialogo, "link")
    assert link.opcoes["text"] == "https://github.com/PedroViniciusMD/c2-integral"


def test_link_do_sobre_abre_o_repositorio(janela_sem_tela, monkeypatch):
    from src.ui import dialogos

    abertos = []
    monkeypatch.setattr(dialogos.webbrowser, "open", abertos.append)
    escolher_ajuda(janela_sem_tela, "Sobre")
    link = encontrar_nome(dialogos_abertos(janela_sem_tela)[0], "link")

    link.opcoes["ligacoes"]["<Button-1>"](SimpleNamespace(widget=link))

    assert abertos == ["https://github.com/PedroViniciusMD/c2-integral"]


@pytest.mark.parametrize("rotulo", ["Como escrever expressões", "Sobre"])
@pytest.mark.parametrize("modo", ["Esc", "Fechar", "X"])
def test_dialogo_fecha_com_esc_botao_ou_x(janela_sem_tela, rotulo, modo):
    escolher_ajuda(janela_sem_tela, rotulo)
    [dialogo] = dialogos_abertos(janela_sem_tela)

    if modo == "Esc":
        dialogo.opcoes["ligacoes"]["<Escape>"](SimpleNamespace(widget=dialogo))
    elif modo == "Fechar":
        botao(dialogo, "Fechar").invoke()
    else:
        dialogo.protocolos["WM_DELETE_WINDOW"]()

    assert dialogo.destruido and not dialogo.com_grab
    assert dialogos_abertos(janela_sem_tela) == []


def test_menu_abre_um_dialogo_por_vez(janela_sem_tela):
    escolher_ajuda(janela_sem_tela, "Sobre")
    escolher_ajuda(janela_sem_tela, "Sobre")
    [sobre] = dialogos_abertos(janela_sem_tela)

    escolher_ajuda(janela_sem_tela, "Como escrever expressões")

    [ajuda] = dialogos_abertos(janela_sem_tela)
    assert sobre.destruido
    assert ajuda.titulo == "Como escrever expressões"


@pytest.mark.parametrize("rotulo", ["Como escrever expressões", "Sobre"])
def test_dialogo_aberto_nao_bloqueia_calculo_em_andamento(
    janela_controlada, renderizacao_falha, rotulo
):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    assert estado_calculo(janela_controlada) == "Calculando..."

    escolher_ajuda(janela_controlada, rotulo)
    janela_controlada.despachante.executar_proxima()
    janela_controlada.executar_agendado()

    assert texto_visivel(janela_controlada, "x**3/3 + C")
    assert len(dialogos_abertos(janela_controlada)) == 1


@pytest.fixture
def passos_desenhados(monkeypatch):
    """Troca o desenho do passo a passo por um registro dos passos recebidos."""
    from src.ui import dialogos

    desenhados = []

    def desenhar(dialogo, passos):
        desenhados.append(passos)
        return WidgetFalso(dialogo, name="passos")

    monkeypatch.setattr(dialogos, "renderizar_passos", desenhar)
    return desenhados


def test_ver_passo_a_passo_fica_indisponivel_sem_resultado(janela_sem_tela):
    passos = botao(janela_sem_tela, "Ver passo a passo")

    assert passos.opcoes["state"] == "disabled"
    passos.invoke()
    assert dialogos_abertos(janela_sem_tela) == []


def test_ver_passo_a_passo_abre_janela_com_os_passos(
    janela_sem_tela, renderizacao_falha, passos_desenhados
):
    from src.core.passos import gerar_passos

    calcular(janela_sem_tela, "indefinida", "x*e^x")
    passos = botao(janela_sem_tela, "Ver passo a passo")
    assert passos.opcoes["state"] == "normal"

    passos.invoke()

    [dialogo] = dialogos_abertos(janela_sem_tela)
    assert dialogo.titulo == "Passo a passo"
    assert dialogo.mestre is janela_sem_tela
    assert dialogo.com_grab
    x = sp.Symbol("x")
    assert passos_desenhados == [gerar_passos(x * sp.exp(x))]
    assert passos_desenhados[0][0].descricao.startswith("Integração por partes")


def test_janela_do_passo_a_passo_fecha_com_esc(
    janela_sem_tela, renderizacao_falha, passos_desenhados
):
    calcular(janela_sem_tela, "indefinida", "x^2")
    botao(janela_sem_tela, "Ver passo a passo").invoke()
    [dialogo] = dialogos_abertos(janela_sem_tela)

    dialogo.opcoes["ligacoes"]["<Escape>"](SimpleNamespace(widget=dialogo))

    assert dialogo.destruido and not dialogo.com_grab
    assert dialogos_abertos(janela_sem_tela) == []


def test_definida_mostra_f_de_b_menos_f_de_a(
    janela_sem_tela, renderizacao_falha, passos_desenhados
):
    calcular(janela_sem_tela, "definida", "x^2", "0", "2")
    botao(janela_sem_tela, "Ver passo a passo").invoke()

    [passos] = passos_desenhados
    assert passos[-1].descricao.startswith("Teorema Fundamental do Cálculo")
    assert passos[-1].texto.endswith("= 8/3")


def test_falha_do_desenho_mostra_os_passos_em_texto(
    janela_sem_tela, renderizacao_falha, monkeypatch
):
    from src.core.passos import gerar_passos, texto_passos
    from src.ui import dialogos

    def falhar(_dialogo, _passos):
        raise RuntimeError("falha do canvas")

    monkeypatch.setattr(dialogos, "renderizar_passos", falhar)
    calcular(janela_sem_tela, "indefinida", "x^2")

    botao(janela_sem_tela, "Ver passo a passo").invoke()

    [dialogo] = dialogos_abertos(janela_sem_tela)
    texto = encontrar_nome(dialogo, "texto_passos")
    esperado = texto_passos(gerar_passos(sp.Symbol("x") ** 2))
    assert texto.get("1.0", "end-1c") == esperado
    assert "Regra da potência" in esperado
    assert texto.opcoes["state"] == "disabled"


def test_integral_sem_regra_mostra_passo_a_passo_indisponivel(
    janela_sem_tela, renderizacao_falha, passos_desenhados
):
    from src.core.passos import MENSAGEM_INDISPONIVEL, Passo

    calcular(janela_sem_tela, "definida", "e^(x^x)", "0", "1")
    botao(janela_sem_tela, "Ver passo a passo").invoke()

    assert passos_desenhados == [[Passo(MENSAGEM_INDISPONIVEL)]]


def test_falha_do_passo_a_passo_preserva_resultado(
    janela_sem_tela, renderizacao_falha, monkeypatch
):
    from src.ui import tarefas

    def falhar(*_argumentos):
        raise RuntimeError("falha do SymPy")

    monkeypatch.setattr(tarefas, "gerar_passos", falhar)
    calcular(janela_sem_tela, "indefinida", "x^2")

    assert texto_visivel(janela_sem_tela, "x**3/3 + C")
    assert erro_do_campo(janela_sem_tela, "Mensagens").opcoes["text"] == ""
    assert botao(janela_sem_tela, "Ver passo a passo").opcoes["state"] == "disabled"
    assert botao(janela_sem_tela, "Copiar").opcoes["state"] == "normal"


def concluir_calculo_e_grafico(raiz):
    """Entrega o resultado e o gráfico, deixando o passo a passo pendente."""
    for _ in range(2):
        raiz.despachante.executar_proxima()
        raiz.executar_agendado()
    [(tipo, *_resto)] = raiz.despachante.tarefas
    assert tipo == "passos"


def test_passo_a_passo_roda_no_processo_de_calculo(janela_controlada, monkeypatch):
    enviados = []
    original = janela_controlada.despachante.enviar

    def enviar(tipo, operacao, argumentos, invalidar=(), em_processo=False):
        enviados.append((tipo, em_processo))
        return original(tipo, operacao, argumentos, invalidar, em_processo)

    monkeypatch.setattr(janela_controlada.despachante, "enviar", enviar)
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    concluir_calculo_e_grafico(janela_controlada)

    assert ("passos", True) in enviados


def test_tempo_esgotado_no_passo_a_passo_so_desabilita_o_botao(
    janela_controlada, renderizacao_falha
):
    from src.ui.despachante import mensagem_tempo_esgotado

    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    concluir_calculo_e_grafico(janela_controlada)
    assert botao(janela_controlada, "Ver passo a passo").opcoes["state"] == "disabled"
    tipo, identificador, _operacao, _argumentos = (
        janela_controlada.despachante.tarefas.pop(0)
    )

    janela_controlada.despachante.respostas.put(
        (tipo, identificador, None, (mensagem_tempo_esgotado(10), None))
    )
    janela_controlada.executar_agendado()

    assert texto_visivel(janela_controlada, "x**3/3 + C")
    assert erro_do_campo(janela_controlada, "Mensagens").opcoes["text"] == ""
    assert botao(janela_controlada, "Ver passo a passo").opcoes["state"] == "disabled"
    assert estado_calculo(janela_controlada) == ""


def test_cancelar_passo_a_passo_preserva_resultado(
    janela_controlada, renderizacao_falha
):
    entrada_do_campo(janela_controlada, "Expressão").insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    concluir_calculo_e_grafico(janela_controlada)
    tarefa = janela_controlada.despachante.tarefas.pop(0)
    assert botao(janela_controlada, "Cancelar").opcoes["state"] == "normal"

    botao(janela_controlada, "Cancelar").invoke()
    janela_controlada.despachante.concluir(tarefa)
    janela_controlada.executar_agendado()

    assert texto_visivel(janela_controlada, "x**3/3 + C")
    assert (
        erro_do_campo(janela_controlada, "Mensagens").opcoes["text"]
        == "Passo a passo cancelado."
    )
    assert botao(janela_controlada, "Ver passo a passo").opcoes["state"] == "disabled"
    assert botao(janela_controlada, "Cancelar").opcoes["state"] == "disabled"
    assert estado_calculo(janela_controlada) == ""


def test_editar_expressao_descarta_passo_a_passo(
    janela_sem_tela, renderizacao_falha, passos_desenhados
):
    calcular(janela_sem_tela, "indefinida", "x^2")
    assert botao(janela_sem_tela, "Ver passo a passo").opcoes["state"] == "normal"

    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x")

    assert botao(janela_sem_tela, "Ver passo a passo").opcoes["state"] == "disabled"


def test_editar_durante_passo_a_passo_descarta_resposta_antiga(
    janela_controlada, renderizacao_falha
):
    entrada = entrada_do_campo(janela_controlada, "Expressão")
    entrada.insert(0, "x^2")
    botao(janela_controlada, "Calcular").invoke()
    concluir_calculo_e_grafico(janela_controlada)
    tarefa = janela_controlada.despachante.tarefas.pop(0)

    entrada.insert(0, "x")
    janela_controlada.despachante.concluir(tarefa)
    janela_controlada.executar_agendado()

    assert botao(janela_controlada, "Ver passo a passo").opcoes["state"] == "disabled"


def test_figura_do_passo_a_passo_tem_o_tamanho_do_conteudo():
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from src.core.passos import gerar_passos
    from src.ui.dialogos import montar_figura_passos

    x = sp.Symbol("x")
    figura = montar_figura_passos(gerar_passos(x * sp.sin(x) ** 2))
    desenhador = FigureCanvasAgg(figura).get_renderer()

    caixa_figura = figura.bbox
    assert caixa_figura.width > 300 and caixa_figura.height > 300
    for texto in figura.texts:
        caixa = texto.get_window_extent(desenhador)
        assert caixa.x0 >= 0 and caixa.y0 >= 0
        assert caixa.x1 <= caixa_figura.width and caixa.y1 <= caixa_figura.height


def test_widget_do_passo_a_passo_nao_corta_a_figura():
    """Com Tk de verdade: o widget precisa ter o tamanho final da figura."""
    import tkinter as tk

    from src.core.passos import gerar_passos
    from src.ui.dialogos import renderizar_passos

    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("sem tela para o Tkinter")
    try:
        raiz.withdraw()
        recipiente = renderizar_passos(raiz, gerar_passos(sp.Symbol("x") ** 2))
        figura = recipiente._figura_passos
        widget = figura.canvas.get_tk_widget()
        largura, altura = figura.get_size_inches() * 100

        assert widget.winfo_reqwidth() == pytest.approx(largura, abs=1)
        assert widget.winfo_reqheight() == pytest.approx(altura, abs=1)
        assert largura > 200
    finally:
        raiz.destroy()


@pytest.fixture
def dialogo_salvar(monkeypatch):
    """Simula o diálogo de salvar e a caixa de erro do Tkinter."""
    from src.ui import painel_grafico

    estado = SimpleNamespace(resposta="", pedidos=[], erros=[])

    def perguntar(**opcoes):
        estado.pedidos.append(opcoes)
        return estado.resposta

    monkeypatch.setattr(painel_grafico.filedialog, "asksaveasfilename", perguntar)
    monkeypatch.setattr(
        painel_grafico.messagebox,
        "showerror",
        lambda titulo, mensagem, **_opcoes: estado.erros.append((titulo, mensagem)),
    )
    return estado


def _calcular_com_grafico(janela, monkeypatch, expressao="x^2"):
    from src.ui import painel_grafico, painel_resultado

    figuras = []
    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda _area, figura: figuras.append(figura) or WidgetFalso(),
    )
    entrada_do_campo(janela, "Expressão").insert(0, expressao)
    botao(janela, "Calcular").invoke()
    return figuras


def test_salvar_grafico_fica_desabilitado_sem_grafico(janela_sem_tela, monkeypatch):
    salvar = botao(janela_sem_tela, "Salvar gráfico…")
    assert salvar.opcoes["state"] == "disabled"

    _calcular_com_grafico(janela_sem_tela, monkeypatch)
    assert salvar.opcoes["state"] == "normal"

    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x")
    assert salvar.opcoes["state"] == "disabled"


def test_salvar_grafico_fica_desabilitado_quando_o_grafico_falha(
    janela_sem_tela, monkeypatch
):
    salvar = botao(janela_sem_tela, "Salvar gráfico…")
    _calcular_com_grafico(janela_sem_tela, monkeypatch)

    encontrar_nome(janela_sem_tela, "faixa_direita").insert(0, "-20")
    assert salvar.opcoes["state"] == "disabled"
    botao(janela_sem_tela, "Atualizar gráfico").invoke()

    assert encontrar_nome(janela_sem_tela, "erro_faixa").opcoes["text"]
    assert salvar.opcoes["state"] == "disabled"


def test_salvar_grafico_desabilitado_se_o_canvas_falhar(janela_sem_tela, monkeypatch):
    from src.ui import painel_grafico, painel_resultado

    monkeypatch.setattr(
        painel_resultado, "renderizar_formula", lambda *_: WidgetFalso()
    )
    monkeypatch.setattr(
        painel_grafico,
        "incorporar_grafico",
        lambda *_: (_ for _ in ()).throw(RuntimeError("canvas falhou")),
    )
    entrada_do_campo(janela_sem_tela, "Expressão").insert(0, "x^2")
    botao(janela_sem_tela, "Calcular").invoke()

    assert botao(janela_sem_tela, "Salvar gráfico…").opcoes["state"] == "disabled"


def test_salvar_grafico_continua_visivel_na_integral_definida(
    janela_sem_tela, monkeypatch
):
    encontrar_texto(janela_sem_tela, "Definida").invoke()
    entrada_do_campo(janela_sem_tela, "Limite inferior").insert(0, "0")
    entrada_do_campo(janela_sem_tela, "Limite superior").insert(0, "2")
    _calcular_com_grafico(janela_sem_tela, monkeypatch)

    salvar = botao(janela_sem_tela, "Salvar gráfico…")
    assert not visivel(botao(janela_sem_tela, "Atualizar gráfico"))
    assert visivel(salvar)
    assert salvar.opcoes["state"] == "normal"


def test_salvar_grafico_cancelado_nao_grava_nada(
    janela_sem_tela, monkeypatch, dialogo_salvar
):
    from src.ui import painel_grafico

    gravados = []
    monkeypatch.setattr(
        painel_grafico, "salvar_figura", lambda *argumentos: gravados.append(argumentos)
    )
    _calcular_com_grafico(janela_sem_tela, monkeypatch)

    for resposta in ("", ()):
        dialogo_salvar.resposta = resposta
        botao(janela_sem_tela, "Salvar gráfico…").invoke()

    assert len(dialogo_salvar.pedidos) == 2
    assert gravados == []
    assert dialogo_salvar.erros == []


def test_salvar_grafico_abre_dialogo_e_grava_a_figura_atual(
    janela_sem_tela, monkeypatch, dialogo_salvar, tmp_path
):
    figuras = _calcular_com_grafico(janela_sem_tela, monkeypatch)
    destino = tmp_path / "meu-grafico.svg"
    dialogo_salvar.resposta = str(destino)

    botao(janela_sem_tela, "Salvar gráfico…").invoke()

    (pedido,) = dialogo_salvar.pedidos
    assert pedido["initialfile"] == "grafico-integral.png"
    assert pedido["defaultextension"] == ".png"
    assert [padrao for _nome, padrao in pedido["filetypes"]] == ["*.png", "*.svg"]
    assert pedido["parent"] is janela_sem_tela
    assert b"<svg" in destino.read_bytes()
    assert figuras[-1].axes
    assert dialogo_salvar.erros == []


def test_erro_ao_salvar_grafico_mostra_mensagem_sem_fechar(
    janela_sem_tela, monkeypatch, dialogo_salvar, tmp_path
):
    _calcular_com_grafico(janela_sem_tela, monkeypatch)
    destino = tmp_path / "sem-pasta" / "grafico.png"
    dialogo_salvar.resposta = str(destino)

    botao(janela_sem_tela, "Salvar gráfico…").invoke()

    ((titulo, mensagem),) = dialogo_salvar.erros
    assert titulo == "Salvar gráfico"
    assert mensagem.startswith(f"Não foi possível salvar o gráfico em {destino}: ")
    assert not getattr(janela_sem_tela, "destruido", False)
    assert botao(janela_sem_tela, "Salvar gráfico…").opcoes["state"] == "normal"


def test_salvar_grafico_com_extensao_desconhecida_mostra_mensagem(
    janela_sem_tela, monkeypatch, dialogo_salvar, tmp_path
):
    _calcular_com_grafico(janela_sem_tela, monkeypatch)
    destino = tmp_path / "grafico.jpg"
    dialogo_salvar.resposta = str(destino)

    botao(janela_sem_tela, "Salvar gráfico…").invoke()

    assert dialogo_salvar.erros == [
        ("Salvar gráfico", "Formato não suportado. Use um arquivo .png ou .svg.")
    ]
    assert not destino.exists()
