"""Linha de ações: botões Calcular, Cancelar e Copiar e o aviso de progresso."""

import tkinter as tk


class BarraAcoes:
    """Ocupa a linha 3 do conteúdo da janela."""

    def __init__(self, conteudo):
        quadro = tk.Frame(conteudo)
        quadro.grid(row=3, column=0, sticky="w", pady=(12, 0))
        self._estado = tk.Label(quadro, name="estado_calculo", text="")
        self._estado.grid(row=0, column=3, sticky="w", padx=(12, 0))
        self.botao_calcular = tk.Button(quadro, text="Calcular")
        self.botao_calcular.grid(row=0, column=0, sticky="w")
        self.botao_cancelar = tk.Button(quadro, text="Cancelar", state="disabled")
        self.botao_cancelar.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.botao_copiar = tk.Button(quadro, text="Copiar", state="disabled")
        self.botao_copiar.grid(row=0, column=2, sticky="w", padx=(8, 0))

    def mostrar_progresso(self, ocupado):
        self._estado.config(text="Calculando..." if ocupado else "")

    def permitir_cancelar(self, permitir):
        self.botao_cancelar.config(state="normal" if permitir else "disabled")

    def permitir_copia(self, permitir):
        self.botao_copiar.config(state="normal" if permitir else "disabled")
