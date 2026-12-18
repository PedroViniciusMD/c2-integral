from types import SimpleNamespace


class MenuFalso:
    def __init__(self, master=None, **opcoes):
        self.master = master
        self.opcoes = opcoes
        self.cascatas = []
        self.comandos = []

    def add_cascade(self, **opcoes):
        self.cascatas.append(opcoes)

    def add_command(self, **opcoes):
        self.comandos.append(opcoes)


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


def test_menus_aparecem_na_ordem_e_cada_um_recebe_seus_itens(monkeypatch):
    from src.ui import menus

    monkeypatch.setattr(menus, "tk", SimpleNamespace(Menu=MenuFalso))
    raiz = RaizFalsa()
    barra = menus.BarraMenus(raiz)

    exemplos = barra.adicionar_menu("Exemplos")
    ajuda = barra.adicionar_menu("Ajuda")
    ajuda.add_command(label="Como escrever expressões")
    ajuda.add_command(label="Sobre")

    assert [cascata["label"] for cascata in raiz.opcoes["menu"].cascatas] == [
        "Exemplos",
        "Ajuda",
    ]
    assert exemplos.comandos == []
    assert [comando["label"] for comando in ajuda.comandos] == [
        "Como escrever expressões",
        "Sobre",
    ]
