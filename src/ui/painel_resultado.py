"""Área de mensagens e de resultado (texto copiável e fórmula renderizada)."""

import tkinter as tk


def renderizar_formula(area, formula, linha=1):
    """Desenha a fórmula MathText em um quadro novo dentro de ``area``.

    O quadro ocupa a linha ``linha`` da grade de ``area``.
    """
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure

    figura = Figure(figsize=(4.5, 1), dpi=100)
    recipiente = None
    try:
        recipiente = tk.Frame(area)
        figura.text(0.02, 0.5, formula, ha="left", va="center", fontsize=18)
        canvas = FigureCanvasTkAgg(figura, master=recipiente)
        widget = canvas.get_tk_widget()
        canvas.draw()
        widget.grid(row=0, column=0, sticky="ew")
        recipiente.columnconfigure(0, weight=1)
        recipiente.grid(row=linha, column=0, sticky="ew")
        recipiente._figura_resultado = figura
        return recipiente
    except Exception:
        try:
            if recipiente is not None:
                recipiente.destroy()
        finally:
            figura.clear()
        raise


class PainelResultado:
    """Ocupa a linha 4 do conteúdo da janela."""

    def __init__(self, conteudo):
        saida = tk.Frame(conteudo)
        saida.grid(row=4, column=0, sticky="ew", pady=(16, 0))
        saida.columnconfigure(0, weight=1)
        tk.Label(saida, text="Mensagens").grid(row=0, column=0, sticky="w")
        self.mensagem_geral = tk.Label(saida, name="mensagem_geral", text="", fg="red")
        self.mensagem_geral.grid(row=1, column=0, sticky="w")
        tk.Label(saida, text="Resultado").grid(row=2, column=0, sticky="w")
        self._aviso = tk.Label(saida, name="aviso_resultado", text="")
        self._aviso.grid(row=3, column=0, sticky="w")
        self._aviso.grid_remove()
        self._area = tk.Frame(saida)
        self._area.grid(row=4, column=0, sticky="ew")
        self._area.columnconfigure(0, weight=1)
        self._texto = tk.Text(
            self._area,
            name="resultado_textual",
            height=2,
            width=40,
            wrap="char",
            relief="flat",
            state="disabled",
        )
        self._texto.grid(row=0, column=0, sticky="ew")
        self._barra = tk.Scrollbar(
            self._area, orient="vertical", command=self._texto.yview
        )
        self._barra.grid(row=0, column=1, sticky="ns")
        self._texto.config(yscrollcommand=self._barra.set)
        self._texto.grid_remove()
        self._barra.grid_remove()
        self._visualizacao = None

    def _atualizar_texto(self, texto):
        self._texto.config(state="normal")
        self._texto.delete("1.0", "end")
        if texto:
            self._texto.insert("1.0", texto)
        self._texto.config(state="disabled")
        self._texto.yview_moveto(0)
        if texto:
            self._texto.grid()
            self._barra.grid()
        else:
            self._texto.grid_remove()
            self._barra.grid_remove()

    def _atualizar_aviso(self, aviso):
        self._aviso.config(text=aviso or "")
        if aviso:
            self._aviso.grid()
        else:
            self._aviso.grid_remove()

    def mostrar(self, texto, formula, aviso=None):
        """Mostra o texto e, se possível, a fórmula; se ela falhar, fica o texto.

        ``aviso`` aparece acima do resultado, por exemplo quando o valor é só
        numérico.
        """
        self._atualizar_aviso(aviso)
        self._atualizar_texto(texto)
        if formula is not None:
            try:
                self._visualizacao = renderizar_formula(self._area, formula)
            except Exception:  # noqa: BLE001, S110 - fica só o texto
                pass

    def mostrar_mensagem(self, mensagem):
        self.mensagem_geral.config(text=mensagem)

    def limpar(self):
        """Remove o resultado e descarta a figura da fórmula."""
        if self._visualizacao is not None:
            try:
                self._visualizacao.destroy()
            finally:
                figura = getattr(self._visualizacao, "_figura_resultado", None)
                if figura is not None:
                    figura.clear()
                self._visualizacao = None
        self._atualizar_aviso(None)
        self._atualizar_texto("")
        self.mensagem_geral.config(text="")
