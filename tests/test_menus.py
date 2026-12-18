from types import SimpleNamespace


class MenuFalso:
    def __init__(self, master=None, **opcoes):
        self.master = master
        self.opcoes = opcoes
        self.cascatas = []

    def add_cascade(self, **opcoes):
        self.cascatas.append(opcoes)


class RaizFalsa:
    def __init__(self):
        self.opcoes = {}

    def config(self, **opcoes):
        self.opcoes.update(opcoes)


def test_barra_so_aparece_quando_recebe_o_primeiro_menu(monkeypatch):
    from src.ui import menus

    monkeypatch.setattr(menus, "tk", SimpleNamespace(Menu=MenuFalso))
    raiz = RaizFalsa()
    barra = menus.BarraMenus(raiz)

    assert "menu" not in raiz.opcoes

    ajuda = barra.adicionar_menu("Ajuda")
    exemplos = barra.adicionar_menu("Exemplos")

    barra_tk = raiz.opcoes["menu"]
    assert barra_tk.cascatas == [
        {"label": "Ajuda", "menu": ajuda},
        {"label": "Exemplos", "menu": exemplos},
    ]
    assert ajuda.master is barra_tk and ajuda.opcoes == {"tearoff": False}
