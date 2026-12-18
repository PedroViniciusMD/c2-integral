"""Formulário de entrada: tipo de integral, expressão e limites."""

import tkinter as tk


def _campo(pai, titulo, nome_entrada, nome_erro, variavel):
    pai.columnconfigure(0, weight=1)
    tk.Label(pai, text=titulo).grid(row=0, column=0, sticky="w")
    entrada = tk.Entry(pai, name=nome_entrada, textvariable=variavel)
    entrada.grid(row=1, column=0, sticky="ew")
    erro = tk.Label(pai, name=nome_erro, text="", fg="red")
    erro.grid(row=2, column=0, sticky="w")
    return entrada, erro


class Formulario:
    """Ocupa as linhas 0 a 2 do conteúdo da janela."""

    def __init__(self, conteudo, raiz):
        self.tipo = tk.StringVar(master=raiz, value="indefinida")
        self.expressao = tk.StringVar(master=raiz)
        self.inferior = tk.StringVar(master=raiz)
        self.superior = tk.StringVar(master=raiz)

        selecao = tk.Frame(conteudo)
        selecao.grid(row=0, column=0, sticky="w")
        self.radio_indefinida = tk.Radiobutton(
            selecao, text="Indefinida", variable=self.tipo, value="indefinida"
        )
        self.radio_indefinida.grid(row=0, column=0, sticky="w")
        self.radio_definida = tk.Radiobutton(
            selecao, text="Definida", variable=self.tipo, value="definida"
        )
        self.radio_definida.grid(row=0, column=1, sticky="w", padx=(12, 0))

        campo_expressao = tk.Frame(conteudo)
        campo_expressao.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        entrada_expressao, self.erro_expressao = _campo(
            campo_expressao,
            "Expressão",
            "entrada_expressao",
            "erro_expressao",
            self.expressao,
        )
        # Prévia em notação matemática, logo abaixo do campo Expressão.
        self.area_previa = tk.Frame(campo_expressao, name="previa_expressao")
        self.area_previa.grid(row=3, column=0, sticky="ew")
        self.area_previa.columnconfigure(0, weight=1)

        self._campos_limites = tk.Frame(conteudo)
        self._campos_limites.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self._campos_limites.columnconfigure(0, weight=1)
        self._campos_limites.columnconfigure(1, weight=1)

        campo_inferior = tk.Frame(self._campos_limites)
        campo_inferior.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        entrada_inferior, self.erro_inferior = _campo(
            campo_inferior,
            "Limite inferior",
            "entrada_inferior",
            "erro_inferior",
            self.inferior,
        )

        campo_superior = tk.Frame(self._campos_limites)
        campo_superior.grid(row=0, column=1, sticky="ew")
        entrada_superior, self.erro_superior = _campo(
            campo_superior,
            "Limite superior",
            "entrada_superior",
            "erro_superior",
            self.superior,
        )

        self.campos_texto = (entrada_expressao, entrada_inferior, entrada_superior)
        self.atualizar_limites()

    def definida(self):
        return self.tipo.get() == "definida"

    def entradas(self):
        """Lê os campos na thread principal para enviar ao cálculo."""
        return (
            self.tipo.get(),
            self.expressao.get(),
            self.inferior.get(),
            self.superior.get(),
        )

    def preencher(self, tipo, expressao, inferior="", superior=""):
        """Substitui tipo, expressão e limites e mostra os limites do tipo.

        Não calcula: quem chama decide o que fazer depois de preencher.
        """
        self.tipo.set(tipo)
        self.expressao.set(expressao)
        self.inferior.set(inferior)
        self.superior.set(superior)
        self.atualizar_limites()

    def atualizar_limites(self):
        """Mostra os limites só para a integral definida."""
        if self.definida():
            self._campos_limites.grid()
        else:
            self._campos_limites.grid_remove()

    def rotulo_erro(self, campo):
        """Rótulo de erro do campo indicado por ``campo_entrada``, se houver."""
        return {
            "expressao": self.erro_expressao,
            "limite_inferior": self.erro_inferior,
            "limite_superior": self.erro_superior,
        }.get(campo)

    def limpar_erros(self):
        for rotulo in (self.erro_expressao, self.erro_inferior, self.erro_superior):
            rotulo.config(text="")
