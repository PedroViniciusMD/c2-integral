"""Montagem da janela principal da calculadora de integrais.

Cada parte da tela tem seu módulo; aqui elas são posicionadas e ligadas
ao ``Controlador``, que concentra o comportamento.
"""

import tkinter as tk
from functools import partial

from src.ui.acoes import BarraAcoes
from src.ui.ajuda import NOME_APLICATIVO, TITULO_AJUDA, TITULO_SOBRE
from src.ui.controlador import Controlador
from src.ui.despachante import Despachante
from src.ui.dialogos import Dialogos
from src.ui.exemplos import EXEMPLOS
from src.ui.formulario import Formulario
from src.ui.menus import BarraMenus
from src.ui.painel_grafico import PainelGrafico
from src.ui.painel_historico import PainelHistorico
from src.ui.painel_resultado import PainelResultado
from src.ui.previa import PreviaExpressao


def criar_janela(raiz):
    """Monta a interface inicial em uma raiz Tkinter existente."""
    raiz.title(NOME_APLICATIVO)
    raiz.columnconfigure(0, weight=1)
    raiz.rowconfigure(0, weight=1)

    conteudo = tk.Frame(raiz)
    conteudo.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
    conteudo.columnconfigure(0, weight=1)
    conteudo.rowconfigure(5, weight=1)

    formulario = Formulario(conteudo, raiz)
    acoes = BarraAcoes(conteudo)
    resultado = PainelResultado(conteudo)
    grafico = PainelGrafico(conteudo, raiz)
    historico = PainelHistorico(conteudo)
    menus = BarraMenus(raiz)
    previa = PreviaExpressao(raiz, formulario.area_previa, formulario.expressao)
    dialogos = Dialogos(raiz)
    controlador = Controlador(
        raiz,
        formulario,
        acoes,
        resultado,
        grafico,
        Despachante(),
        historico,
        abrir_passos=dialogos.abrir_passos,
    )

    formulario.radio_indefinida.config(command=controlador.alternar_tipo)
    formulario.radio_definida.config(command=controlador.alternar_tipo)
    acoes.botao_calcular.config(command=controlador.calcular)
    acoes.botao_cancelar.config(command=controlador.cancelar)
    acoes.botao_copiar.config(command=controlador.copiar)
    acoes.botao_passos.config(command=controlador.ver_passos)
    grafico.botao_atualizar.config(command=controlador.atualizar_grafico)
    historico.ao_escolher(partial(_carregar_exemplo, formulario, controlador))
    for campo in formulario.campos_texto:
        for tecla in ("<Return>", "<KP_Enter>"):
            campo.bind(tecla, lambda _evento: controlador.calcular())

    formulario.expressao.trace_add("write", controlador.limpar_saida)
    # Digitação, exemplos e histórico gravam na variável: todos atualizam a prévia.
    formulario.expressao.trace_add("write", previa.agendar)
    formulario.inferior.trace_add("write", controlador.invalidar_limite)
    formulario.superior.trace_add("write", controlador.invalidar_limite)
    grafico.esquerda.trace_add("write", controlador.invalidar_faixa)
    grafico.direita.trace_add("write", controlador.invalidar_faixa)
    raiz.protocol("WM_DELETE_WINDOW", partial(_fechar, previa, controlador))

    menu_exemplos = menus.adicionar_menu("Exemplos")
    for indice, exemplo in enumerate(EXEMPLOS):
        if indice and exemplo.tipo != EXEMPLOS[indice - 1].tipo:
            menu_exemplos.add_separator()
        menu_exemplos.add_command(
            label=exemplo.rotulo,
            command=partial(_carregar_exemplo, formulario, controlador, exemplo),
        )

    menu_ajuda = menus.adicionar_menu("Ajuda")
    menu_ajuda.add_command(label=TITULO_AJUDA, command=dialogos.abrir_ajuda)
    menu_ajuda.add_command(label=TITULO_SOBRE, command=dialogos.abrir_sobre)


def _carregar_exemplo(formulario, controlador, exemplo):
    """Preenche o formulário com um exemplo ou item do histórico, sem calcular."""
    formulario.preencher(
        exemplo.tipo, exemplo.expressao, exemplo.inferior, exemplo.superior
    )
    # Ajusta a faixa do gráfico ao tipo e descarta a saída anterior.
    controlador.alternar_tipo()


def _fechar(previa, controlador):
    """Descarta a prévia pendente antes de o controlador fechar a janela."""
    previa.fechar()
    controlador.fechar()


def abrir_janela():
    """Abre a janela principal e inicia o ciclo de eventos do Tkinter."""
    raiz = tk.Tk()
    criar_janela(raiz)
    raiz.mainloop()
