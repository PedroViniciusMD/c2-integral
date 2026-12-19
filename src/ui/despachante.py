"""Fila de trabalho que roda cálculo e gráfico fora da thread do Tkinter.

As threads daqui nunca tocam em widgets: cada resposta vai para
``respostas`` e a janela a consome na thread principal.

Tarefas enviadas com ``em_processo=True`` rodam num processo separado
(método ``spawn``), que pode ser encerrado de verdade: quando a tarefa fica
obsoleta (novo cálculo, saída limpa, cancelamento ou janela fechada) ou passa
de ``TEMPO_LIMITE_CALCULO``. Os argumentos e o retorno dessas tarefas
atravessam o processo por pickle.
"""

import multiprocessing
from collections import deque
from multiprocessing.connection import wait
from queue import Queue
from threading import Condition, Thread

TEMPO_LIMITE_CALCULO = 10.0
"""Tempo máximo, em segundos, de uma tarefa executada em processo separado."""

_SEM_RESPOSTA = object()


def mensagem_tempo_esgotado(limite):
    segundos = f"{limite:g}".replace(".", ",")
    return f"Tempo esgotado: o cálculo passou de {segundos} s e foi interrompido."


def _executar(operacao, argumentos):
    """Roda a tarefa e devolve ``(resposta, erro)`` sem deixar exceções saírem."""
    try:
        return operacao(*argumentos), None
    except (ValueError, TypeError) as excecao:
        return None, (str(excecao), getattr(excecao, "campo_entrada", None))
    except Exception:  # noqa: BLE001 - o worker não pode morrer
        return None, (None, None)


def _servir(conexao):
    """Laço do processo de cálculo: recebe tarefas e devolve respostas."""
    while True:
        try:
            operacao, argumentos = conexao.recv()
        except EOFError:
            return
        except Exception:  # noqa: BLE001 - tarefa que não pôde ser lida
            conexao.send((None, (None, None)))
            continue
        resposta = _executar(operacao, argumentos)
        try:
            conexao.send(resposta)
        except Exception:  # noqa: BLE001 - resposta que não passa por pickle
            conexao.send((None, (None, None)))


class _ProcessoCalculo:
    """Processo filho reaproveitável enquanto não for interrompido."""

    def __init__(self, contexto):
        self._conexao, filho = contexto.Pipe()
        self._processo = contexto.Process(
            target=_servir, args=(filho,), name="calculo-integral", daemon=True
        )
        self._processo.start()
        filho.close()
        self.interrompido = False

    def executar(self, operacao, argumentos, limite):
        """Devolve ``(resposta, erro)``, ``None`` se o tempo acabar ou
        ``_SEM_RESPOSTA`` se o processo morrer antes de responder."""
        try:
            self._conexao.send((operacao, argumentos))
        except Exception:  # noqa: BLE001 - tarefa que não passa por pickle
            return None, (None, None)
        if not wait([self._conexao, self._processo.sentinel], timeout=limite):
            return None
        try:
            if self._conexao.poll():
                return self._conexao.recv()
        except (EOFError, OSError):
            pass
        return _SEM_RESPOSTA

    def vivo(self):
        return self._processo.is_alive()

    def interromper(self):
        """Pede o fim do processo sem esperar; pode ser chamado de qualquer
        thread."""
        self.interrompido = True
        self._processo.terminate()

    def encerrar(self):
        """Encerra o processo e espera ele terminar, liberando a CPU."""
        self.interromper()
        self._processo.join(timeout=2)
        if self._processo.is_alive():
            self._processo.kill()
            self._processo.join()
        self._conexao.close()


class Despachante:
    def __init__(self, tempo_limite=TEMPO_LIMITE_CALCULO):
        self.respostas = Queue()
        self.tempo_limite = tempo_limite
        self._contexto = multiprocessing.get_context("spawn")
        self._condicao = Condition()
        self._versoes = {"calculo": 0, "grafico": 0, "passos": 0}
        self._tarefas = deque()
        self._ativos = 0
        self._encerrado = False
        self._ocioso = None
        self._em_execucao = []
        for _ in range(2):
            Thread(target=self._trabalhar, daemon=True).start()

    def _obsoleta(self, tipo, identificador):
        return self._encerrado or identificador != self._versoes[tipo]

    def _descartar_pendentes(self):
        self._tarefas = deque(
            tarefa
            for tarefa in self._tarefas
            if not self._obsoleta(tarefa[0], tarefa[1])
        )
        for tipo, identificador, processo in self._em_execucao:
            if self._obsoleta(tipo, identificador):
                processo.interromper()

    def invalidar(self, *tipos):
        with self._condicao:
            for tipo in tipos:
                self._versoes[tipo] += 1
            self._descartar_pendentes()

    def enviar(self, tipo, operacao, argumentos, invalidar=(), em_processo=False):
        with self._condicao:
            if self._encerrado:
                return None
            for outro_tipo in invalidar:
                self._versoes[outro_tipo] += 1
            self._versoes[tipo] += 1
            self._descartar_pendentes()
            identificador = self._versoes[tipo]
            self._tarefas.append(
                (tipo, identificador, operacao, argumentos, em_processo)
            )
            self._condicao.notify()
            return identificador

    def atual(self, tipo, identificador):
        with self._condicao:
            return not self._obsoleta(tipo, identificador)

    def tem_trabalho(self):
        with self._condicao:
            return bool(self._tarefas or self._ativos or not self.respostas.empty())

    def fechar(self):
        with self._condicao:
            self._encerrado = True
            self._tarefas.clear()
            self._descartar_pendentes()
            ocioso, self._ocioso = self._ocioso, None
            self._condicao.notify_all()
        if ocioso is not None:
            ocioso.encerrar()

    def _executar_em_processo(self, tipo, identificador, operacao, argumentos):
        with self._condicao:
            processo, self._ocioso = self._ocioso, None
        if processo is None:
            try:
                processo = _ProcessoCalculo(self._contexto)
            except Exception:  # noqa: BLE001 - o worker não pode morrer
                return None, (None, None)
        entrada = (tipo, identificador, processo)
        with self._condicao:
            if self._obsoleta(tipo, identificador):
                processo.interromper()
            else:
                self._em_execucao.append(entrada)
        resposta = _SEM_RESPOSTA
        if not processo.interrompido:
            resposta = processo.executar(operacao, argumentos, self.tempo_limite)
        with self._condicao:
            if entrada in self._em_execucao:
                self._em_execucao.remove(entrada)
            cancelado = processo.interrompido
            reaproveitar = (
                resposta is not None
                and resposta is not _SEM_RESPOSTA
                and not cancelado
                and processo.vivo()
                and not self._encerrado
                and self._ocioso is None
            )
            if reaproveitar:
                self._ocioso = processo
        if not reaproveitar:
            processo.encerrar()
        if cancelado:
            return _SEM_RESPOSTA
        if resposta is None:
            return None, (mensagem_tempo_esgotado(self.tempo_limite), None)
        if resposta is _SEM_RESPOSTA:
            return None, (None, None)
        return resposta

    def _trabalhar(self):
        while True:
            with self._condicao:
                while not self._tarefas and not self._encerrado:
                    self._condicao.wait()
                if self._encerrado:
                    return
                tipo, identificador, operacao, argumentos, em_processo = (
                    self._tarefas.popleft()
                )
                if identificador != self._versoes[tipo]:
                    continue
                self._ativos += 1
            try:
                if em_processo:
                    saida = self._executar_em_processo(
                        tipo, identificador, operacao, argumentos
                    )
                else:
                    saida = _executar(operacao, argumentos)
                if saida is not _SEM_RESPOSTA:
                    resposta, erro = saida
                    self.respostas.put((tipo, identificador, resposta, erro))
            finally:
                with self._condicao:
                    self._ativos -= 1
