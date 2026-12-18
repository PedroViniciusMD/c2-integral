"""Fila de trabalho que roda cálculo e gráfico fora da thread do Tkinter.

As threads daqui nunca tocam em widgets: cada resposta vai para
``respostas`` e a janela a consome na thread principal.
"""

from collections import deque
from queue import Queue
from threading import Condition, Thread


class Despachante:
    def __init__(self):
        self.respostas = Queue()
        self._condicao = Condition()
        self._versoes = {"calculo": 0, "grafico": 0}
        self._tarefas = deque()
        self._ativos = 0
        self._encerrado = False
        for _ in range(2):
            Thread(target=self._trabalhar, daemon=True).start()

    def _descartar_pendentes(self):
        self._tarefas = deque(
            tarefa for tarefa in self._tarefas if tarefa[1] == self._versoes[tarefa[0]]
        )

    def invalidar(self, *tipos):
        with self._condicao:
            for tipo in tipos:
                self._versoes[tipo] += 1
            self._descartar_pendentes()

    def enviar(self, tipo, operacao, argumentos, invalidar=()):
        with self._condicao:
            if self._encerrado:
                return None
            for outro_tipo in invalidar:
                self._versoes[outro_tipo] += 1
            self._versoes[tipo] += 1
            self._descartar_pendentes()
            identificador = self._versoes[tipo]
            self._tarefas.append((tipo, identificador, operacao, argumentos))
            self._condicao.notify()
            return identificador

    def atual(self, tipo, identificador):
        with self._condicao:
            return not self._encerrado and identificador == self._versoes[tipo]

    def tem_trabalho(self):
        with self._condicao:
            return bool(self._tarefas or self._ativos or not self.respostas.empty())

    def fechar(self):
        with self._condicao:
            self._encerrado = True
            self._tarefas.clear()
            self._condicao.notify_all()

    def _trabalhar(self):
        while True:
            with self._condicao:
                while not self._tarefas and not self._encerrado:
                    self._condicao.wait()
                if self._encerrado:
                    return
                tipo, identificador, operacao, argumentos = self._tarefas.popleft()
                if identificador != self._versoes[tipo]:
                    continue
                self._ativos += 1
            try:
                try:
                    resposta = operacao(*argumentos)
                    erro = None
                except (ValueError, TypeError) as excecao:
                    resposta = None
                    erro = (str(excecao), getattr(excecao, "campo_entrada", None))
                except Exception:  # noqa: BLE001 - o worker não pode morrer
                    resposta = None
                    erro = (None, None)
                self.respostas.put((tipo, identificador, resposta, erro))
            finally:
                with self._condicao:
                    self._ativos -= 1
