"""Barra de menus da janela.

A barra só é criada e presa à janela quando recebe o primeiro menu, então
enquanto nenhum menu for adicionado a janela fica sem barra.
"""

import tkinter as tk


class BarraMenus:
    def __init__(self, raiz):
        self._raiz = raiz
        self._barra = None

    def adicionar_menu(self, rotulo):
        """Cria um menu suspenso com ``rotulo`` e o devolve para receber itens."""
        if self._barra is None:
            self._barra = tk.Menu(self._raiz)
            self._raiz.config(menu=self._barra)
        menu = tk.Menu(self._barra, tearoff=False)
        self._barra.add_cascade(label=rotulo, menu=menu)
        return menu
