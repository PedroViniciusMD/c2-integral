"""Janelas Ajuda e Sobre, do menu Ajuda, e a janela do passo a passo.

São ``Toplevel`` modais simples: prendem o foco até fechar (botão Fechar,
Esc ou o X da janela), mas não esperam o fechamento com um laço próprio,
então o cálculo em andamento continua e o resultado aparece na janela
principal. O conteúdo da Ajuda e do Sobre vem de ``src.ui.ajuda``; o do
passo a passo vem de ``src.core.passos``.
"""

import tkinter as tk
import webbrowser

from src.core.passos import texto_passos
from src.ui.ajuda import (
    NOME_APLICATIVO,
    TITULO_AJUDA,
    TITULO_SOBRE,
    URL_REPOSITORIO,
    texto_ajuda,
    texto_licenca,
    texto_versao,
)


TITULO_PASSOS = "Passo a passo"

LARGURA_MAXIMA_PASSOS = 900
ALTURA_MAXIMA_PASSOS = 600
"""Tamanho máximo, em pixels, da área visível do passo a passo; o resto rola."""

_MARGEM = 12
_RECUO = 28
_ESPACO = 6
_FONTE_DESCRICAO = 11
_FONTE_FORMULA = 14


def linhas_passos(passos):
    """``(texto, tamanho da fonte, nível)`` de cada linha a desenhar.

    A fórmula vai em MathText; se o MathText não aceitar a fórmula, a linha
    usa o texto simples do passo.
    """
    from matplotlib.mathtext import MathTextParser

    analisador = MathTextParser("agg")
    linhas = []
    for passo in passos:
        descricao = passo.descricao.replace("$", r"\$")
        linhas.append((descricao, _FONTE_DESCRICAO, passo.nivel))
        formula = None
        if passo.formula:
            formula = f"${passo.formula}$"
            try:
                analisador.parse(formula)
            except Exception:  # noqa: BLE001 - fica o texto simples
                formula = None
        if formula is None and passo.texto:
            formula = passo.texto.replace("$", r"\$")
        if formula is not None:
            linhas.append((formula, _FONTE_FORMULA, passo.nivel + 0.5))
    return linhas


def _rolar(area, evento):
    if getattr(evento, "num", None) == 4 or getattr(evento, "delta", 0) > 0:
        area.yview_scroll(-1, "units")
    else:
        area.yview_scroll(1, "units")


def montar_figura_passos(passos):
    """Figura com os passos, já no tamanho do conteúdo (sem Tkinter).

    O tamanho é medido com o renderizador Agg antes de a figura ir para a
    tela: o widget Tk de uma figura fica com o tamanho que ela tinha ao ser
    criado.
    """
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figura = Figure(figsize=(1, 1), dpi=100, facecolor="white")
    desenhador = FigureCanvasAgg(figura).get_renderer()
    largura = altura = 0
    posicoes = []
    for texto, tamanho, nivel in linhas_passos(passos):
        artista = figura.text(0, 0, texto, fontsize=tamanho, va="top")
        caixa = artista.get_window_extent(desenhador)
        x = _MARGEM + nivel * _RECUO
        posicoes.append((artista, x, altura + _MARGEM))
        altura += caixa.height + _ESPACO
        largura = max(largura, x + caixa.width)
    largura, altura = largura + 2 * _MARGEM, altura + 2 * _MARGEM
    figura.set_size_inches(largura / figura.dpi, altura / figura.dpi)
    for artista, x, y in posicoes:
        artista.set_position((x / largura, 1 - y / altura))
    return figura


def renderizar_passos(dialogo, passos):
    """Desenha os passos numa figura, com rolagem se não couberem na tela."""
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

    figura = montar_figura_passos(passos)
    recipiente = None
    try:
        recipiente = tk.Frame(dialogo, name="passos")
        area = tk.Canvas(recipiente, highlightthickness=0, background="white")
        canvas = FigureCanvasTkAgg(figura, master=area)
        canvas.draw()
        widget = canvas.get_tk_widget()
        largura, altura = widget.winfo_reqwidth(), widget.winfo_reqheight()
        area.create_window(0, 0, window=widget, anchor="nw")
        area.config(
            scrollregion=(0, 0, largura, altura),
            width=min(largura, LARGURA_MAXIMA_PASSOS),
            height=min(altura, ALTURA_MAXIMA_PASSOS),
        )
        area.grid(row=0, column=0, sticky="nsew")
        if altura > ALTURA_MAXIMA_PASSOS:
            vertical = tk.Scrollbar(recipiente, orient="vertical", command=area.yview)
            area.config(yscrollcommand=vertical.set)
            vertical.grid(row=0, column=1, sticky="ns")
            for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                dialogo.bind(evento, lambda evento: _rolar(area, evento))
        if largura > LARGURA_MAXIMA_PASSOS:
            horizontal = tk.Scrollbar(
                recipiente, orient="horizontal", command=area.xview
            )
            area.config(xscrollcommand=horizontal.set)
            horizontal.grid(row=1, column=0, sticky="ew")
        recipiente.rowconfigure(0, weight=1)
        recipiente.columnconfigure(0, weight=1)
        recipiente.pack(fill="both", expand=True, padx=12, pady=12)
        recipiente._figura_passos = figura
        return recipiente
    except Exception:
        try:
            if recipiente is not None:
                recipiente.destroy()
        finally:
            figura.clear()
        raise


class Dialogos:
    """Abre os diálogos do menu Ajuda, um de cada vez."""

    def __init__(self, raiz):
        self._raiz = raiz
        self._aberto = None
        self._titulo_aberto = None

    def _criar(self, titulo, redimensionavel=False):
        """Cria a janela modal ou devolve ``None`` se ela já estiver aberta."""
        if self._aberto is not None:
            if self._titulo_aberto == titulo:
                self._aberto.lift()
                self._aberto.focus_set()
                return None
            self.fechar()
        dialogo = tk.Toplevel(self._raiz)
        dialogo.title(titulo)
        dialogo.resizable(redimensionavel, redimensionavel)
        dialogo.transient(self._raiz)
        dialogo.protocol("WM_DELETE_WINDOW", self.fechar)
        dialogo.bind("<Escape>", lambda _evento: self.fechar())
        self._aberto = dialogo
        self._titulo_aberto = titulo
        return dialogo

    def _tornar_modal(self, dialogo):
        tk.Button(dialogo, text="Fechar", command=self.fechar).pack(pady=(0, 12))
        dialogo.focus_set()
        self._prender_foco(dialogo)

    def _prender_foco(self, dialogo):
        if dialogo is not self._aberto:
            return
        try:
            dialogo.grab_set()
        except tk.TclError:
            # No Linux o grab falha enquanto a janela ainda não está visível.
            self._raiz.after(50, lambda: self._prender_foco(dialogo))

    def abrir_ajuda(self):
        dialogo = self._criar(TITULO_AJUDA)
        if dialogo is None:
            return
        texto = texto_ajuda()
        linhas = texto.splitlines()
        area = tk.Text(
            dialogo,
            name="texto_ajuda",
            font="TkFixedFont",
            wrap="none",
            width=max(len(linha) for linha in linhas) + 1,
            height=len(linhas),
            relief="flat",
            padx=12,
            pady=12,
        )
        area.insert("1.0", texto)
        area.config(state="disabled")
        area.pack(padx=12, pady=12)
        self._tornar_modal(dialogo)

    def abrir_sobre(self):
        dialogo = self._criar(TITULO_SOBRE)
        if dialogo is None:
            return
        quadro = tk.Frame(dialogo)
        quadro.pack(padx=24, pady=(20, 12))
        tk.Label(
            quadro, text=NOME_APLICATIVO, font=("TkDefaultFont", 14, "bold")
        ).pack()
        tk.Label(quadro, name="versao", text=texto_versao()).pack(pady=(8, 0))
        tk.Label(quadro, text=texto_licenca()).pack()
        link = tk.Label(
            quadro, name="link", text=URL_REPOSITORIO, fg="blue", cursor="hand2"
        )
        link.pack(pady=(8, 0))
        link.bind("<Button-1>", lambda _evento: webbrowser.open(URL_REPOSITORIO))
        self._tornar_modal(dialogo)

    def abrir_passos(self, passos):
        """Mostra os passos desenhados; se o desenho falhar, em texto simples."""
        dialogo = self._criar(TITULO_PASSOS, redimensionavel=True)
        if dialogo is None:
            return
        try:
            renderizar_passos(dialogo, passos)
        except Exception:  # noqa: BLE001 - mostra os passos em texto
            self._mostrar_passos_em_texto(dialogo, passos)
        self._tornar_modal(dialogo)

    def _mostrar_passos_em_texto(self, dialogo, passos):
        texto = texto_passos(passos)
        linhas = texto.splitlines() or [""]
        quadro = tk.Frame(dialogo)
        quadro.pack(fill="both", expand=True, padx=12, pady=12)
        area = tk.Text(
            quadro,
            name="texto_passos",
            font="TkFixedFont",
            wrap="none",
            width=min(max(len(linha) for linha in linhas) + 1, 100),
            height=min(len(linhas), 30),
            relief="flat",
            padx=12,
            pady=12,
        )
        area.insert("1.0", texto)
        area.config(state="disabled")
        barra = tk.Scrollbar(quadro, orient="vertical", command=area.yview)
        area.config(yscrollcommand=barra.set)
        area.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        quadro.rowconfigure(0, weight=1)
        quadro.columnconfigure(0, weight=1)

    def fechar(self):
        """Fecha o diálogo aberto e devolve o foco à janela principal."""
        dialogo, self._aberto, self._titulo_aberto = self._aberto, None, None
        if dialogo is None:
            return
        dialogo.grab_release()
        dialogo.destroy()
        self._raiz.focus_set()
