"""Lista do histórico da sessão, à direita do conteúdo, e o botão de limpar."""

import tkinter as tk

from src.ui.historico import Historico


class PainelHistorico:
    """Ocupa a coluna 1 do conteúdo, da linha do formulário à do gráfico."""

    def __init__(self, conteudo):
        self.historico = Historico()
        self._ao_escolher = None

        quadro = tk.Frame(conteudo)
        quadro.grid(row=0, column=1, rowspan=6, sticky="nsew", padx=(16, 0))
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(1, weight=1)
        tk.Label(quadro, text="Histórico").grid(row=0, column=0, sticky="w")
        self._lista = tk.Listbox(
            quadro,
            name="lista_historico",
            width=32,
            activestyle="none",
            exportselection=False,
        )
        self._lista.grid(row=1, column=0, sticky="nsew")
        barra = tk.Scrollbar(quadro, orient="vertical", command=self._lista.yview)
        barra.grid(row=1, column=1, sticky="ns")
        self._lista.config(yscrollcommand=barra.set)
        self._lista.bind("<<ListboxSelect>>", self._selecionar)
        self.botao_limpar = tk.Button(
            quadro, text="Limpar histórico", command=self.limpar
        )
        self.botao_limpar.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def ao_escolher(self, funcao):
        """Define quem recebe o ``ItemHistorico`` clicado."""
        self._ao_escolher = funcao

    def registrar(self, tipo, expressao, inferior, superior, resultado):
        if self.historico.registrar(tipo, expressao, inferior, superior, resultado):
            self._atualizar_lista()

    def limpar(self):
        self.historico.limpar()
        self._atualizar_lista()

    def _atualizar_lista(self):
        self._lista.delete(0, "end")
        for item in self.historico.itens:
            self._lista.insert("end", item.rotulo)

    def _selecionar(self, _evento=None):
        selecao = self._lista.curselection()
        if not selecao or self._ao_escolher is None:
            return
        self._ao_escolher(self.historico.itens[selecao[0]])
