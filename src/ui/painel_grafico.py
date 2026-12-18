"""Área do gráfico: faixa de x, botão de atualizar e a figura embutida."""

import tkinter as tk

from src.ui.grafico import montar_figura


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
        self.esquerda = tk.StringVar(master=raiz, value="-10")
        self.direita = tk.StringVar(master=raiz, value="10")

        quadro = tk.Frame(conteudo, relief="groove", borderwidth=1)
        quadro.grid(row=5, column=0, sticky="nsew", pady=(16, 0))
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(3, weight=1)
        tk.Label(quadro, text="Gráfico").grid(row=0, column=0, sticky="w")

        self._campos_faixa = tk.Frame(quadro)
        self._campos_faixa.grid(row=1, column=0, sticky="ew")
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
        except Exception:  # noqa: BLE001 - erro exibido na tela
            if figura is not None:
                figura.clear()
            self._erro.config(text="Não foi possível mostrar o gráfico.")

    def mostrar_erro(self, mensagem):
        texto = "Não foi possível mostrar o gráfico"
        self._erro.config(text=f"{texto}: {mensagem}" if mensagem else f"{texto}.")

    def limpar(self):
        """Remove o gráfico e descarta a figura."""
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
