"""Janelas Ajuda e Sobre, abertas pelo menu Ajuda.

São ``Toplevel`` modais simples: prendem o foco até fechar (botão Fechar,
Esc ou o X da janela), mas não esperam o fechamento com um laço próprio,
então o cálculo em andamento continua e o resultado aparece na janela
principal. O conteúdo vem de ``src.ui.ajuda``.
"""

import tkinter as tk
import webbrowser

from src.ui.ajuda import (
    NOME_APLICATIVO,
    TITULO_AJUDA,
    TITULO_SOBRE,
    URL_REPOSITORIO,
    texto_ajuda,
    texto_licenca,
    texto_versao,
)


class Dialogos:
    """Abre os diálogos do menu Ajuda, um de cada vez."""

    def __init__(self, raiz):
        self._raiz = raiz
        self._aberto = None
        self._titulo_aberto = None

    def _criar(self, titulo):
        """Cria a janela modal ou devolve ``None`` se ela já estiver aberta."""
        if self._aberto is not None:
            if self._titulo_aberto == titulo:
                self._aberto.lift()
                self._aberto.focus_set()
                return None
            self.fechar()
        dialogo = tk.Toplevel(self._raiz)
        dialogo.title(titulo)
        dialogo.resizable(False, False)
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

    def fechar(self):
        """Fecha o diálogo aberto e devolve o foco à janela principal."""
        dialogo, self._aberto, self._titulo_aberto = self._aberto, None, None
        if dialogo is None:
            return
        dialogo.grab_release()
        dialogo.destroy()
        self._raiz.focus_set()
