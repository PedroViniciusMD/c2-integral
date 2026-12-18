"""Histórico dos cálculos da sessão, sem Tkinter e sem salvar em disco.

Guarda os cálculos bem-sucedidos mais recentes, do mais novo para o mais
antigo. A janela mostra a lista e, ao escolher um item, só preenche o
formulário.
"""

from dataclasses import dataclass

LIMITE_HISTORICO = 20


@dataclass(frozen=True)
class ItemHistorico:
    tipo: str
    expressao: str
    inferior: str
    superior: str
    resultado: str

    @property
    def rotulo(self):
        """Texto curto mostrado na lista do histórico.

        Um resultado só numérico já começa com ``≈`` e dispensa o ``=``.
        """
        igual = "" if self.resultado.startswith("≈") else "= "
        if self.tipo == "definida":
            return (
                f"∫ {self.expressao} dx, de {self.inferior} a {self.superior}"
                f" {igual}{self.resultado}"
            )
        return f"∫ {self.expressao} dx {igual}{self.resultado}"

    def mesmo_calculo(self, outro):
        """Mesmo tipo, expressão e limites; o resultado não entra na comparação."""
        return (self.tipo, self.expressao, self.inferior, self.superior) == (
            outro.tipo,
            outro.expressao,
            outro.inferior,
            outro.superior,
        )


class Historico:
    def __init__(self, limite=LIMITE_HISTORICO):
        self._limite = limite
        self._itens = []

    @property
    def itens(self):
        """Itens do mais recente para o mais antigo."""
        return tuple(self._itens)

    def registrar(self, tipo, expressao, inferior, superior, resultado):
        """Guarda o cálculo; devolve ``False`` se repete o último registrado.

        Na integral indefinida os limites não fazem parte do cálculo e são
        descartados.
        """
        if tipo != "definida":
            inferior = superior = ""
        item = ItemHistorico(
            tipo, expressao.strip(), inferior.strip(), superior.strip(), resultado
        )
        if self._itens and self._itens[0].mesmo_calculo(item):
            return False
        self._itens.insert(0, item)
        del self._itens[self._limite :]
        return True

    def limpar(self):
        self._itens.clear()
