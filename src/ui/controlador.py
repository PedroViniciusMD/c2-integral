"""Comportamento da janela: liga os painéis ao despachante.

Tudo aqui roda na thread principal do Tkinter. As tarefas vão para o
despachante e as respostas voltam pela fila, consumidas em
``processar_respostas``, que é o único lugar que atualiza a tela com elas.
"""

from queue import Empty

from src.ui.tarefas import (
    aviso_resultado,
    calcular_tarefa,
    passos_tarefa,
    preparar_grafico_tarefa,
)

MENSAGEM_CANCELADO = "Cálculo cancelado."
MENSAGEM_PASSOS_CANCELADO = "Passo a passo cancelado."


class Controlador:
    def __init__(
        self,
        raiz,
        formulario,
        acoes,
        resultado,
        grafico,
        despachante,
        historico=None,
        abrir_passos=None,
    ):
        self._raiz = raiz
        self._formulario = formulario
        self._acoes = acoes
        self._resultado = resultado
        self._grafico = grafico
        self._despachante = despachante
        self._historico = historico
        self._abrir_passos = abrir_passos
        self._passos = None
        self._texto_copia = None
        self._resultado_atual = None
        self._calculo_pendente = False
        self._grafico_pendente = False
        self._passos_pendente = False
        self._encerrada = False
        self._agendamento = None

    def _atualizar_estado(self):
        self._acoes.mostrar_progresso(
            self._calculo_pendente or self._grafico_pendente or self._passos_pendente
        )
        self._acoes.permitir_cancelar(self._calculo_pendente or self._passos_pendente)
        self._acoes.permitir_passos(self._passos is not None)

    def _agendar_respostas(self):
        if not self._encerrada and self._agendamento is None:
            self._agendamento = self._raiz.after(20, self.processar_respostas)

    def _parar_consulta_se_ocioso(self):
        if self._agendamento is not None and not self._despachante.tem_trabalho():
            self._raiz.after_cancel(self._agendamento)
            self._agendamento = None

    def limpar_grafico(self, *_argumentos):
        self._despachante.invalidar("grafico")
        self._grafico_pendente = False
        self._grafico.limpar()
        self._atualizar_estado()
        self._parar_consulta_se_ocioso()

    def atualizar_grafico(self):
        self.limpar_grafico()
        if self._resultado_atual is None:
            return
        entradas = (
            self._resultado_atual,
            self._formulario.tipo.get(),
            *self._grafico.faixa(),
        )
        self._despachante.enviar("grafico", preparar_grafico_tarefa, entradas)
        self._grafico_pendente = True
        self._atualizar_estado()
        self._agendar_respostas()

    def limpar_passos(self):
        """Descarta o passo a passo, pronto ou em cálculo."""
        self._despachante.invalidar("passos")
        self._passos_pendente = False
        self._passos = None
        self._atualizar_estado()

    def calcular_passos(self):
        """Pede o passo a passo do resultado atual ao processo de cálculo."""
        self.limpar_passos()
        if self._resultado_atual is None:
            return
        self._despachante.enviar(
            "passos", passos_tarefa, (self._resultado_atual,), em_processo=True
        )
        self._passos_pendente = True
        self._atualizar_estado()
        self._agendar_respostas()

    def ver_passos(self):
        if self._passos is not None and self._abrir_passos is not None:
            self._abrir_passos(self._passos)

    def limpar_saida(self, *_argumentos):
        self._despachante.invalidar("calculo")
        self._calculo_pendente = False
        self.limpar_passos()
        self._texto_copia = None
        self._resultado_atual = None
        self.limpar_grafico()
        self._resultado.limpar()
        self._formulario.limpar_erros()
        self._acoes.permitir_copia(False)

    def calcular(self):
        self.limpar_saida()
        self._despachante.enviar(
            "calculo",
            calcular_tarefa,
            self._formulario.entradas(),
            invalidar=("grafico",),
            em_processo=True,
        )
        self._calculo_pendente = True
        self._atualizar_estado()
        self._agendar_respostas()

    def cancelar(self):
        """Encerra o cálculo em andamento; o processo dele é finalizado.

        Se só o passo a passo está em cálculo, o resultado continua na tela e
        apenas o botão Ver passo a passo fica indisponível.
        """
        if not self._calculo_pendente:
            if self._passos_pendente:
                self.limpar_passos()
                self._resultado.mostrar_mensagem(MENSAGEM_PASSOS_CANCELADO)
                self._parar_consulta_se_ocioso()
            return
        self._despachante.invalidar("calculo")
        self._calculo_pendente = False
        self._resultado.mostrar_mensagem(MENSAGEM_CANCELADO)
        self._atualizar_estado()
        self._parar_consulta_se_ocioso()

    def _receber_calculo(self, resposta, erro):
        self._calculo_pendente = False
        if erro is not None:
            mensagem, campo = erro
            rotulo = self._formulario.rotulo_erro(campo)
            texto = mensagem or "Não foi possível calcular a integral."
            if rotulo is None:
                self._resultado.mostrar_mensagem(texto)
            else:
                rotulo.config(text=texto)
            return
        self._resultado_atual, self._texto_copia, formula = resposta
        self._resultado.mostrar(
            self._texto_copia, formula, aviso_resultado(self._resultado_atual)
        )
        self._acoes.permitir_copia(True)
        if self._historico is not None:
            # Editar tipo, expressão ou limites invalida o cálculo pendente,
            # então as entradas atuais são as que produziram este resultado.
            self._historico.registrar(*self._formulario.entradas(), self._texto_copia)
        self.atualizar_grafico()
        self.calcular_passos()

    def _receber_passos(self, resposta, erro):
        # Falha ou tempo esgotado só deixam o botão indisponível.
        self._passos_pendente = False
        self._passos = resposta if erro is None and resposta else None

    def _receber_grafico(self, resposta, erro):
        self._grafico_pendente = False
        if erro is not None:
            mensagem, _campo = erro
            self._grafico.mostrar_erro(mensagem)
        else:
            self._grafico.mostrar(resposta)

    def processar_respostas(self):
        self._agendamento = None
        if self._encerrada:
            return
        while True:
            try:
                tipo, identificador, resposta, erro = (
                    self._despachante.respostas.get_nowait()
                )
            except Empty:
                break
            if not self._despachante.atual(tipo, identificador):
                continue
            if tipo == "calculo":
                self._receber_calculo(resposta, erro)
            elif tipo == "passos":
                self._receber_passos(resposta, erro)
            else:
                self._receber_grafico(resposta, erro)
            self._atualizar_estado()
        if self._despachante.tem_trabalho():
            self._agendar_respostas()

    def copiar(self):
        if self._texto_copia is None:
            return
        try:
            self._raiz.clipboard_clear()
            self._raiz.clipboard_append(self._texto_copia)
        except Exception:  # noqa: BLE001 - erro exibido na tela
            self._resultado.mostrar_mensagem("Não foi possível copiar o resultado.")

    def alternar_tipo(self):
        self._formulario.atualizar_limites()
        self._grafico.mostrar_faixa(not self._formulario.definida())
        self.limpar_saida()

    def invalidar_limite(self, *_argumentos):
        if self._formulario.definida():
            self.limpar_saida()

    def invalidar_faixa(self, *_argumentos):
        if not self._formulario.definida():
            self.limpar_grafico()

    def fechar(self):
        self._encerrada = True
        self._despachante.fechar()
        if self._agendamento is not None:
            self._raiz.after_cancel(self._agendamento)
            self._agendamento = None
        self.limpar_saida()
        self._raiz.destroy()
