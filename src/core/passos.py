"""Passo a passo da resolução de uma integral, em português.

A árvore de regras vem de ``sympy.integrals.manualintegrate.integral_steps``
e é percorrida pelo nome da classe de cada regra. Cada ``Passo`` diz a
técnica usada e traz a expressão em LaTeX compatível com o MathText do
Matplotlib, além de uma versão em texto simples para quando a fórmula não
puder ser desenhada.
"""

from dataclasses import dataclass, fields, is_dataclass

import sympy as sp
from sympy.functions.elementary.hyperbolic import HyperbolicFunction
from sympy.functions.elementary.trigonometric import TrigonometricFunction
from sympy.integrals.manualintegrate import Rule, integral_steps
from sympy.printing.str import StrPrinter

MENSAGEM_INDISPONIVEL = "Passo a passo indisponível para esta integral"

NOMES_SUBSTITUICAO = ("u", "v", "w", "t", "s", "z")
"""Nomes dados às novas variáveis, na ordem em que as substituições aparecem."""


@dataclass(frozen=True)
class Passo:
    """Um passo da resolução.

    ``formula`` é LaTeX sem os cifrões e ``texto`` é a mesma igualdade em
    texto simples. ``nivel`` indica o recuo: os passos de uma integral
    auxiliar ficam um nível abaixo do passo que a criou.
    """

    descricao: str
    formula: str | None = None
    texto: str | None = None
    nivel: int = 0


# Regras que resolvem a integral diretamente, sem integrais auxiliares.
DESCRICOES_ATOMICAS = {
    "ConstantRule": "Integral de uma constante: ∫ k dx = k·x",
    "PowerRule": "Regra da potência: ∫ xⁿ dx = xⁿ⁺¹/(n + 1), com n ≠ −1",
    "NestedPowRule": "Regra da potência aplicada a uma potência de potência",
    "SinRule": "Integral imediata do seno: ∫ sen x dx = −cos x",
    "CosRule": "Integral imediata do cosseno: ∫ cos x dx = sen x",
    "SecTanRule": "Integral imediata: ∫ sec x · tg x dx = sec x",
    "CscCotRule": "Integral imediata: ∫ cossec x · cotg x dx = −cossec x",
    "Sec2Rule": "Integral imediata: ∫ sec² x dx = tg x",
    "Csc2Rule": "Integral imediata: ∫ cossec² x dx = −cotg x",
    "SinhRule": "Integral imediata do seno hiperbólico: ∫ senh x dx = cosh x",
    "CoshRule": "Integral imediata do cosseno hiperbólico: ∫ cosh x dx = senh x",
    "ExpRule": "Integral da exponencial: ∫ aˣ dx = aˣ/ln a (para a = e, ∫ eˣ dx = eˣ)",
    "ReciprocalRule": "Integral de 1/x: ∫ 1/x dx = ln|x|",
    "ArcsinRule": "Integral imediata: ∫ 1/√(1 − x²) dx = arcsen x",
    "ArcsinhRule": "Integral imediata: ∫ 1/√(1 + x²) dx = arcsenh x",
    "ArctanRule": "Integral imediata do tipo 1/(a + b·x²), que resulta em arco tangente",
    "ReciprocalSqrtQuadraticRule": "Fórmula de integração para 1/√(a + b·x + c·x²)",
    "SqrtQuadraticDenomRule": "Fórmula de integração para polinômio/√(a + b·x + c·x²)",
    "SqrtQuadraticRule": "Fórmula de integração para √(a + b·x + c·x²)",
    "DerivativeRule": "A integral de uma derivada é a própria função",
    "DiracDeltaRule": "Integral do delta de Dirac, que resulta no degrau de Heaviside",
    "JacobiRule": "Integral de um polinômio de Jacobi",
    "GegenbauerRule": "Integral de um polinômio de Gegenbauer",
    "ChebyshevTRule": "Integral de um polinômio de Chebyshev de primeira espécie",
    "ChebyshevURule": "Integral de um polinômio de Chebyshev de segunda espécie",
    "LegendreRule": "Integral de um polinômio de Legendre",
    "HermiteRule": "Integral de um polinômio de Hermite",
    "LaguerreRule": "Integral de um polinômio de Laguerre",
    "AssocLaguerreRule": "Integral de um polinômio de Laguerre associado",
    "CiRule": "Integral especial: resulta no cosseno integral Ci",
    "ChiRule": "Integral especial: resulta no cosseno hiperbólico integral Chi",
    "EiRule": "Integral especial: resulta na exponencial integral Ei",
    "SiRule": "Integral especial: resulta no seno integral Si",
    "ShiRule": "Integral especial: resulta no seno hiperbólico integral Shi",
    "LiRule": "Integral especial: resulta no logaritmo integral li",
    "ErfRule": "Integral especial: resulta na função erro (erf)",
    "FresnelCRule": "Integral especial: resulta na integral de Fresnel C",
    "FresnelSRule": "Integral especial: resulta na integral de Fresnel S",
    "PolylogRule": "Integral especial: resulta no polilogaritmo",
    "UpperGammaRule": "Integral especial: resulta na função gama incompleta",
    "EllipticFRule": "Integral especial: resulta na integral elíptica de primeira espécie",
    "EllipticERule": "Integral especial: resulta na integral elíptica de segunda espécie",
}


def descricao_generica(nome_regra):
    """Texto de uma regra que este módulo não conhece."""
    return f"Regra do SymPy ({nome_regra})"


class _ImpressoraTexto(StrPrinter):
    """``sstr`` mais legível: ``x^2`` e ``∫ (f) dx`` em vez de ``Integral``."""

    def _print_Pow(self, expr, rational=False):
        return super()._print_Pow(expr, rational).replace("**", "^")

    def _print_Integral(self, expr):
        funcao = self._print(expr.function)
        if not expr.function.is_Atom:
            funcao = f"({funcao})"
        variavel = self._print(expr.variables[0])
        return f"∫ {funcao} d{variavel}"


def texto_legivel(expressao):
    """Expressão SymPy em texto simples, com ``^`` para potências."""
    return _ImpressoraTexto().doprint(expressao).replace("**", "^")


@dataclass(frozen=True)
class _Bruto:
    """Trecho de fórmula já pronto, em LaTeX e em texto."""

    latex: str
    texto: str


def _como_latex(parte):
    return parte.latex if isinstance(parte, _Bruto) else sp.latex(parte)


def _como_texto(parte):
    return parte.texto if isinstance(parte, _Bruto) else texto_legivel(parte)


def _igualdade(*partes):
    """``(latex, texto)`` de ``parte1 = parte2 = ...``."""
    latex = " = ".join(_como_latex(parte) for parte in partes)
    texto = " = ".join(_como_texto(parte) for parte in partes)
    return latex, texto


def _juntar(*partes, separador_latex=r",\quad ", separador_texto=", "):
    """Junta várias igualdades já prontas numa só linha."""
    return _Bruto(
        separador_latex.join(_como_latex(parte) for parte in partes),
        separador_texto.join(_como_texto(parte) for parte in partes),
    )


def _latex_coeficiente(constante):
    """LaTeX de ``constante`` antes de um produto: ``3 ``, ``-`` ou ``(a + b) ``."""
    if constante == -1:
        return "-"
    latex = sp.latex(constante)
    if constante.is_Add:
        latex = rf"\left({latex}\right)"
    return f"{latex} "


def _diferencial(nome, fator, variavel):
    """``nome = fator dvariavel``, com parênteses se ``fator`` for uma soma."""
    latex, texto = sp.latex(fator), texto_legivel(fator)
    if fator.is_Add:
        latex, texto = rf"\left({latex}\right)", f"({texto})"
    return _Bruto(
        rf"{nome} = {latex}\, d{sp.latex(variavel)}", f"{nome} = {texto} d{variavel}"
    )


def contem_regra_desconhecida(regra):
    """``True`` se algum ramo usado da árvore for ``DontKnowRule``."""
    nome = type(regra).__name__
    if nome == "DontKnowRule":
        return True
    if nome == "AlternativeRule":
        return all(contem_regra_desconhecida(item) for item in regra.alternatives)
    return any(contem_regra_desconhecida(filha) for filha in _regras_filhas(regra))


def _regras_filhas(regra):
    if not is_dataclass(regra):
        return
    for campo in fields(regra):
        valor = getattr(regra, campo.name)
        pilha = [valor]
        while pilha:
            item = pilha.pop()
            if isinstance(item, Rule):
                yield item
            elif isinstance(item, (list, tuple)):
                pilha.extend(item)


def _alternativa(regra):
    """Primeira alternativa resolvida, como faz o próprio SymPy."""
    for item in regra.alternatives:
        if not contem_regra_desconhecida(item):
            return item
    return regra.alternatives[0]


class _Gerador:
    """Percorre a árvore de regras acumulando os passos."""

    def __init__(self):
        self.passos = []
        # Integrando que o pai sabe que a regra filha integra; o SymPy às
        # vezes guarda na filha uma forma diferente (por exemplo, sem a
        # constante que o pai já tirou da integral).
        self._integrandos = {}

    def adicionar(self, descricao, nivel, *partes):
        formula = texto = None
        if partes:
            formula, texto = _igualdade(*partes)
        self.passos.append(Passo(descricao, formula, texto, nivel))

    def regra(self, regra, nivel, nomes):
        nome = type(regra).__name__
        tratador = getattr(self, f"_regra_{nome}", None)
        if tratador is not None:
            tratador(regra, nivel, nomes)
            return
        descricao = DESCRICOES_ATOMICAS.get(nome) or descricao_generica(nome)
        self._atomica(descricao, regra, nivel, nomes)

    # Auxiliares de exibição
    @staticmethod
    def _mostrar(expressao, nomes):
        return sp.sympify(expressao).xreplace(nomes)

    def _integral(self, integrando, variavel, nomes):
        return sp.Integral(
            self._mostrar(integrando, nomes), self._mostrar(variavel, nomes)
        )

    def _integral_da_regra(self, regra, nomes):
        integrando = self._integrandos.get(id(regra))
        if integrando is not None:
            return self._integral(integrando, regra.variable, nomes)
        integrando = sp.sympify(regra.integrand)
        if type(regra).__name__ == "URule" and integrando.has(regra.u_var):
            # O SymPy às vezes guarda o integrando já escrito em u; para
            # mostrar a integral original, u volta a ser a expressão em x.
            integrando = sp.cancel(integrando.subs(regra.u_var, regra.u_func))
        return self._integral(integrando, regra.variable, nomes)

    def _resultado(self, regra, nomes):
        return self._mostrar(regra.eval(), nomes)

    @staticmethod
    def _novo_nome(nomes):
        usados = {str(simbolo) for simbolo in nomes.values()}
        for nome in NOMES_SUBSTITUICAO:
            if nome not in usados:
                return sp.Symbol(nome)
        return sp.Symbol(f"u_{len(usados)}")

    def _atomica(self, descricao, regra, nivel, nomes):
        integral = self._integral_da_regra(regra, nomes)
        try:
            resultado = self._resultado(regra, nomes)
        except Exception:  # noqa: BLE001 - mostra só a técnica
            self.adicionar(descricao, nivel, integral)
            return
        self.adicionar(descricao, nivel, integral, resultado)

    # Regras compostas
    def _regra_AlternativeRule(self, regra, nivel, nomes):
        self.regra(_alternativa(regra), nivel, nomes)

    def _regra_DontKnowRule(self, regra, nivel, nomes):
        self.adicionar(
            MENSAGEM_INDISPONIVEL, nivel, self._integral_da_regra(regra, nomes)
        )

    def _regra_AddRule(self, regra, nivel, nomes):
        termos = [self._integral_da_regra(filha, nomes) for filha in regra.substeps]
        soma = _juntar(*termos, separador_latex=" + ", separador_texto=" + ")
        self.adicionar(
            "Linearidade: a integral da soma é a soma das integrais",
            nivel,
            self._integral_da_regra(regra, nomes),
            soma,
        )
        for filha in regra.substeps:
            self.regra(filha, nivel + 1, nomes)

    def _regra_ConstantTimesRule(self, regra, nivel, nomes):
        constante = self._mostrar(regra.constant, nomes)
        interna = self._integral(regra.other, regra.variable, nomes)
        produto = _Bruto(
            f"{_latex_coeficiente(constante)}{sp.latex(interna)}",
            f"{texto_legivel(constante)} · {texto_legivel(interna)}",
        )
        self.adicionar(
            f"Linearidade: a constante {texto_legivel(constante)} sai da integral",
            nivel,
            self._integral_da_regra(regra, nomes),
            produto,
        )
        self._integrandos[id(regra.substep)] = regra.other
        self.regra(regra.substep, nivel + 1, nomes)

    def _regra_URule(self, regra, nivel, nomes):
        variavel = self._mostrar(regra.variable, nomes)
        funcao = self._mostrar(regra.u_func, nomes)
        nova = self._novo_nome(nomes)
        internos = {**nomes, regra.u_var: nova}
        derivada = sp.diff(funcao, variavel)
        diferencial = _diferencial(f"d{nova}", derivada, variavel)
        self.adicionar(
            f"Substituição {nova} = {texto_legivel(funcao)}",
            nivel,
            _juntar(_Bruto(*_igualdade(nova, funcao)), diferencial),
        )
        self.adicionar(
            f"Reescrevendo a integral em função de {nova}",
            nivel,
            self._integral_da_regra(regra, nomes),
            self._integral_da_regra(regra.substep, internos),
        )
        self.regra(regra.substep, nivel + 1, internos)
        self._voltar_variavel(regra, nivel, nomes, nova, funcao, variavel)

    def _voltar_variavel(self, regra, nivel, nomes, nova, funcao, variavel):
        try:
            resultado = self._resultado(regra, nomes)
        except Exception:  # noqa: BLE001 - sem o resultado, sem o passo
            return
        self.adicionar(
            f"Voltando à variável {variavel} com {nova} = {texto_legivel(funcao)}",
            nivel,
            self._integral_da_regra(regra, nomes),
            resultado,
        )

    def _partes_inicio(self, regra, nivel, nomes, variavel):
        u = self._mostrar(regra.u, nomes)
        dv = self._mostrar(regra.dv, nomes)
        diferencial = _diferencial("dv", dv, variavel)
        self.adicionar(
            f"Integração por partes com u = {texto_legivel(u)} e {diferencial.texto}",
            nivel,
            _juntar(_Bruto(*_igualdade(sp.Symbol("u"), u)), diferencial),
        )
        return u, dv

    def _regra_PartsRule(self, regra, nivel, nomes):
        variavel = self._mostrar(regra.variable, nomes)
        u, dv = self._partes_inicio(regra, nivel, nomes, variavel)
        v = self._resultado(regra.v_step, nomes)
        self.adicionar(
            "Calculando v = ∫ dv",
            nivel,
            sp.Symbol("v"),
            self._integral(dv, variavel, nomes),
            v,
        )
        self.regra(regra.v_step, nivel + 1, nomes)
        du = sp.diff(u, variavel)
        if regra.second_step is not None:
            segundo = self._integral_da_regra(regra.second_step, nomes)
        else:
            segundo = sp.Integral(v * du, variavel)
        formula = _Bruto(
            rf"{sp.latex(u * v)} - {sp.latex(segundo)}",
            f"{texto_legivel(u * v)} - {texto_legivel(segundo)}",
        )
        self.adicionar(
            "Aplicando ∫ u dv = u·v − ∫ v du",
            nivel,
            self._integral_da_regra(regra, nomes),
            formula,
        )
        if regra.second_step is not None:
            self.regra(regra.second_step, nivel + 1, nomes)

    def _regra_CyclicPartsRule(self, regra, nivel, nomes):
        variavel = self._mostrar(regra.variable, nomes)
        self.adicionar(
            "Integração por partes cíclica: a integral original volta a aparecer",
            nivel,
            self._integral_da_regra(regra, nomes),
        )
        for partes in regra.parts_rules:
            self._partes_inicio(partes, nivel + 1, nomes, variavel)
        self._atomica("Isolando a integral original na equação", regra, nivel, nomes)

    def _descricao_reescrita(self, regra):
        nome = type(regra).__name__
        if nome == "CompleteSquareRule":
            return "Completando o quadrado"
        integrando = sp.sympify(regra.integrand)
        variavel = regra.variable
        termos = sp.Add.make_args(sp.expand(regra.rewritten))
        if (
            integrando.is_rational_function(variavel)
            and not integrando.is_polynomial(variavel)
            and len(termos) > 1
        ):
            return "Frações parciais: decompondo a fração em termos mais simples"
        if integrando.has(TrigonometricFunction):
            return "Identidade trigonométrica: reescrevendo o integrando"
        if integrando.has(HyperbolicFunction):
            return "Identidade hiperbólica: reescrevendo o integrando"
        return "Reescrita do integrando numa forma equivalente"

    def _regra_RewriteRule(self, regra, nivel, nomes):
        self.adicionar(
            self._descricao_reescrita(regra),
            nivel,
            self._integral_da_regra(regra, nomes),
            self._integral(regra.rewritten, regra.variable, nomes),
        )
        self._integrandos[id(regra.substep)] = regra.rewritten
        self.regra(regra.substep, nivel + 1, nomes)

    _regra_CompleteSquareRule = _regra_RewriteRule

    def _regra_PiecewiseRule(self, regra, nivel, nomes):
        self.adicionar(
            "Função definida por partes: cada trecho é integrado separadamente",
            nivel,
            self._integral_da_regra(regra, nomes),
        )
        for filha, condicao in regra.subfunctions:
            condicao = self._mostrar(condicao, nomes)
            self.adicionar(
                f"Trecho em que {texto_legivel(condicao)}",
                nivel + 1,
                _Bruto(sp.latex(condicao), texto_legivel(condicao)),
            )
            self.regra(filha, nivel + 2, nomes)

    def _regra_HeavisideRule(self, regra, nivel, nomes):
        self.adicionar(
            "Degrau de Heaviside: integra-se a função que multiplica o degrau",
            nivel,
            self._integral_da_regra(regra, nomes),
        )
        self.regra(regra.substep, nivel + 1, nomes)
        self._atomica("Resultado com o degrau de Heaviside", regra, nivel, nomes)

    def _regra_TrigSubstitutionRule(self, regra, nivel, nomes):
        variavel = self._mostrar(regra.variable, nomes)
        theta = sp.Symbol("theta")
        internos = {**nomes, regra.theta: theta}
        funcao = self._mostrar(regra.func, internos)
        self.adicionar(
            f"Substituição trigonométrica {variavel} = {texto_legivel(funcao)}",
            nivel,
            variavel,
            funcao,
        )
        self.adicionar(
            "Reescrevendo a integral em função de θ",
            nivel,
            self._integral_da_regra(regra, nomes),
            self._integral(regra.rewritten, regra.theta, internos),
        )
        self.regra(regra.substep, nivel + 1, internos)
        self._voltar_variavel(regra, nivel, nomes, theta, funcao, variavel)


def passos_da_regra(regra, nivel=0):
    """Lista de ``Passo`` de uma árvore de regras de ``integral_steps``."""
    gerador = _Gerador()
    gerador.regra(regra, nivel, {})
    return gerador.passos


def _valor_no_limite(primitiva, variavel, ponto, direcao):
    valor = primitiva.subs(variavel, ponto)
    if valor.has(sp.nan, sp.zoo, sp.oo, -sp.oo) or valor.is_finite is False:
        valor = sp.limit(primitiva, variavel, ponto, direcao)
    return valor


def _passo_teorema_fundamental(expressao, primitiva, inferior, superior, valor, x):
    integral = _Bruto(
        sp.latex(sp.Integral(expressao, x)).replace(
            r"\int",
            rf"\int_{{{sp.latex(inferior)}}}^{{{sp.latex(superior)}}}",
            1,
        ),
        f"∫ de {texto_legivel(inferior)} a {texto_legivel(superior)} de "
        f"({texto_legivel(expressao)}) dx",
    )
    partes = [integral, _Bruto("F(b) - F(a)", "F(b) - F(a)")]
    try:
        crescente = bool(inferior <= superior)
        em_b = _valor_no_limite(primitiva, x, superior, "-" if crescente else "+")
        em_a = _valor_no_limite(primitiva, x, inferior, "+" if crescente else "-")
        partes.append(
            _Bruto(
                rf"\left({sp.latex(em_b)}\right) - \left({sp.latex(em_a)}\right)",
                f"({texto_legivel(em_b)}) - ({texto_legivel(em_a)})",
            )
        )
        if valor is None:
            valor = sp.simplify(em_b - em_a)
    except Exception:  # noqa: BLE001 - mostra só F(b) − F(a)
        pass
    if valor is not None:
        partes.append(valor)
    return Passo(
        "Teorema Fundamental do Cálculo: aplicando F(b) − F(a)",
        *_igualdade(*partes),
    )


def gerar_passos(expressao, inferior=None, superior=None, resultado=None):
    """Passos da integral de ``expressao`` em relação a ``x``.

    Sem limites, termina com a primitiva ``+ C``. Com limites, termina com a
    aplicação de F(b) − F(a); ``resultado``, se informado, é o valor final já
    calculado. Se o SymPy não souber resolver algum ramo, devolve um único
    passo com ``MENSAGEM_INDISPONIVEL``.
    """
    x = sp.Symbol("x")
    regra = integral_steps(expressao, x)
    if contem_regra_desconhecida(regra):
        return [Passo(MENSAGEM_INDISPONIVEL)]
    passos = passos_da_regra(regra)
    primitiva = regra.eval()
    integral = sp.Integral(expressao, x)
    if inferior is None:
        final = _Bruto(f"{sp.latex(primitiva)} + C", f"{texto_legivel(primitiva)} + C")
        passos.append(
            Passo(
                "Resultado, somando a constante de integração C",
                *_igualdade(integral, final),
            )
        )
        return passos
    passos.append(
        Passo(
            "Primitiva encontrada",
            *_igualdade(_Bruto("F(x)", "F(x)"), primitiva),
        )
    )
    passos.append(
        _passo_teorema_fundamental(
            expressao, primitiva, inferior, superior, resultado, x
        )
    )
    return passos


def texto_passos(passos):
    """Os passos em texto simples, um por linha, com recuo por nível."""
    linhas = []
    for passo in passos:
        recuo = "    " * passo.nivel
        linhas.append(f"{recuo}{passo.descricao}")
        if passo.texto:
            linhas.append(f"{recuo}    {passo.texto}")
    return "\n".join(linhas)


def regra_conhecida(nome_regra):
    """``True`` se a regra tem texto próprio, e não o genérico."""
    return nome_regra in DESCRICOES_ATOMICAS or hasattr(
        _Gerador, f"_regra_{nome_regra}"
    )
