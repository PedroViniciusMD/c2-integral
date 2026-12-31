"""Área do gráfico: faixa de x, botões de atualizar e salvar e a figura."""

import tkinter as tk
from tkinter import filedialog, messagebox

from src.ui.grafico import (
    EXTENSAO_PADRAO_GRAFICO,
    NOME_ARQUIVO_GRAFICO,
    TIPOS_ARQUIVO_GRAFICO,
    mensagem_erro_salvar,
    montar_figura,
    salvar_figura,
)

TITULO_SALVAR = "Salvar gráfico"


def incorporar_grafico(area, figura):
    """Coloca a figura do Matplotlib em um quadro novo dentro de ``area``."""
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

    recipiente = None
    try:
        recipiente = tk.Frame(area)
        canvas = FigureCanvasTkAgg(figura, master=recipiente)
        widget = canvas.get_tk_widget()
        canvas.draw()
        widget.grid(row=0, column=0, sticky="nsew")
        recipiente.columnconfigure(0, weight=1)
        recipiente.rowconfigure(0, weight=1)
        recipiente.grid(row=0, column=0, sticky="nsew")
        return recipiente
    except Exception:
        try:
            if recipiente is not None:
                recipiente.destroy()
        finally:
            figura.clear()
        raise


class PainelGrafico:
    """Ocupa a linha 5 do conteúdo da janela, a que cresce com ela."""

    def __init__(self, conteudo, raiz):
        self._raiz = raiz
        self.esquerda = tk.StringVar(master=raiz, value="-10")
        self.direita = tk.StringVar(master=raiz, value="10")

        quadro = tk.Frame(conteudo, relief="groove", borderwidth=1)
        quadro.grid(row=5, column=0, sticky="nsew", pady=(16, 0))
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(3, weight=1)
        tk.Label(quadro, text="Gráfico").grid(row=0, column=0, sticky="w")

        linha = tk.Frame(quadro)
        linha.grid(row=1, column=0, sticky="w")
        self._campos_faixa = tk.Frame(linha)
        self._campos_faixa.grid(row=0, column=0, sticky="w")
        tk.Label(self._campos_faixa, text="Faixa de x").grid(
            row=0, column=0, sticky="w"
        )
        tk.Entry(
            self._campos_faixa,
            name="faixa_esquerda",
            width=12,
            textvariable=self.esquerda,
        ).grid(row=0, column=1, padx=(8, 4))
        tk.Label(self._campos_faixa, text="até").grid(row=0, column=2)
        tk.Entry(
            self._campos_faixa,
            name="faixa_direita",
            width=12,
            textvariable=self.direita,
        ).grid(row=0, column=3, padx=(4, 8))
        self._erro = tk.Label(quadro, name="erro_faixa", text="", fg="red")
        self._erro.grid(row=2, column=0, sticky="w")
        self._area = tk.Frame(quadro)
        self._area.grid(row=3, column=0, sticky="nsew")
        self._area.columnconfigure(0, weight=1)
        self._area.rowconfigure(0, weight=1)
        self.botao_atualizar = tk.Button(self._campos_faixa, text="Atualizar gráfico")
        self.botao_atualizar.grid(row=0, column=4)
        # Fica fora da faixa de x para continuar visível na integral definida.
        self.botao_salvar = tk.Button(
            linha, text="Salvar gráfico…", state="disabled", command=self.salvar
        )
        self.botao_salvar.grid(row=0, column=1, padx=(8, 0))

        self._figura = None
        self._widget = None

    def faixa(self):
        return self.esquerda.get(), self.direita.get()

    def mostrar_faixa(self, visivel):
        """A faixa de x só vale para a integral indefinida."""
        if visivel:
            self._campos_faixa.grid()
        else:
            self._campos_faixa.grid_remove()

    def mostrar(self, dados):
        """Monta e mostra a figura; uma falha aparece como erro do gráfico."""
        figura = None
        try:
            figura = montar_figura(dados)
            widget = incorporar_grafico(self._area, figura)
            self._figura = figura
            self._widget = widget
            self._permitir_salvar(True)
        except Exception:  # noqa: BLE001 - erro exibido na tela
            if figura is not None:
                figura.clear()
            self._permitir_salvar(False)
            self._erro.config(text="Não foi possível mostrar o gráfico.")

    def mostrar_erro(self, mensagem):
        self._permitir_salvar(False)
        texto = "Não foi possível mostrar o gráfico"
        self._erro.config(text=f"{texto}: {mensagem}" if mensagem else f"{texto}.")

    def _permitir_salvar(self, permitido):
        self.botao_salvar.config(state="normal" if permitido else "disabled")

    def salvar(self):
        """Pergunta onde salvar e grava a figura atual em PNG ou SVG."""
        if self._figura is None:
            return
        caminho = filedialog.asksaveasfilename(
            parent=self._raiz,
            title=TITULO_SALVAR,
            initialfile=NOME_ARQUIVO_GRAFICO,
            defaultextension=EXTENSAO_PADRAO_GRAFICO,
            filetypes=TIPOS_ARQUIVO_GRAFICO,
        )
        if not caminho:
            return
        try:
            salvar_figura(self._figura, caminho)
        except (OSError, ValueError) as erro:
            messagebox.showerror(
                TITULO_SALVAR, mensagem_erro_salvar(caminho, erro), parent=self._raiz
            )

    def limpar(self):
        """Remove o gráfico e descarta a figura."""
        self._permitir_salvar(False)
        if self._widget is not None:
            try:
                self._widget.destroy()
            finally:
                self._widget = None
                if self._figura is not None:
                    self._figura.clear()
                    self._figura = None
        elif self._figura is not None:
            self._figura.clear()
            self._figura = None
        self._erro.config(text="")
