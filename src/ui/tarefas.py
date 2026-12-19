"""Trabalho pesado executado pelo despachante, sem nenhum widget Tk."""

from decimal import Decimal

import sympy as sp

from src.core.passos import MENSAGEM_INDISPONIVEL, Passo, gerar_passos
from src.ui.grafico import preparar_dados_grafico, validar_faixa
from src.ui.interface import (
    processar_integral_definida,
    processar_integral_indefinida,
)

ALGARISMOS_SIGNIFICATIVOS = 5
"""Precisão fixa do valor aproximado: 8/3 ≈ 2,6667 e 1/3000 ≈ 0,00033333.

Valores com módulo menor que 10⁻⁴ ou a partir de 10⁵ usam notação
científica (1,2346e5 no texto, 1,2346 × 10⁵ na fórmula).
"""

AVISO_NUMERICO = "Sem solução simbólica. Valor numérico aproximado:"


def calcular_tarefa(tipo, expressao, inferior, superior):
    """Calcula a integral e já prepara o texto e a fórmula do resultado."""
    if tipo == "definida":
        resultado = processar_integral_definida(expressao, inferior, superior)
    else:
        resultado = processar_integral_indefinida(expressao)
    texto = texto_para_copia(resultado)
    try:
        formula = mathtext_resultado(resultado)
    except Exception:  # noqa: BLE001 - sem fórmula, fica só o texto
        formula = None
    return resultado, texto, formula


def passos_tarefa(resultado):
    """Passo a passo de um resultado já calculado.

    Roda no processo de cálculo, como tarefa própria, depois que o resultado
    já está na tela. Sem solução simbólica não há passos a mostrar.
    """
    if resultado.numerico:
        return [Passo(MENSAGEM_INDISPONIVEL)]
    return gerar_passos(
        resultado.expressao,
        resultado.limite_inferior,
        resultado.limite_superior,
        resultado.resultado if resultado.limite_inferior is not None else None,
    )


def preparar_grafico_tarefa(resultado, tipo, esquerda, direita):
    """Amostra os dados do gráfico; a figura é montada na thread principal."""
    faixa = None
    if tipo == "indefinida":
        faixa = validar_faixa(esquerda, direita)
    return preparar_dados_grafico(resultado, faixa)


def _sem_zeros_finais(numero):
    return numero.rstrip("0").rstrip(".") if "." in numero else numero


def decompor_aproximado(valor):
    """Arredonda ``valor`` a ``ALGARISMOS_SIGNIFICATIVOS`` algarismos.

    Devolve ``(mantissa, expoente)``, com ponto decimal na mantissa e
    ``expoente`` ``None`` quando não há notação científica.
    """
    numero = Decimal(str(sp.N(valor, 30)))
    if numero == 0:
        return "0", None
    casas = ALGARISMOS_SIGNIFICATIVOS - 1
    expoente = numero.adjusted()
    if -4 <= expoente < ALGARISMOS_SIGNIFICATIVOS:
        fixo = f"{numero:.{max(0, casas - expoente)}f}"
        return _sem_zeros_finais(fixo), None
    mantissa = f"{numero.scaleb(-expoente):.{casas}f}"
    if abs(Decimal(mantissa)) >= 10:
        expoente += 1
        mantissa = f"{numero.scaleb(-expoente):.{casas}f}"
    return _sem_zeros_finais(mantissa), expoente


def formatar_aproximado(valor):
    """Texto do valor com vírgula decimal: ``2,6667`` ou ``1,2346e5``."""
    mantissa, expoente = decompor_aproximado(valor)
    texto = mantissa.replace(".", ",")
    return texto if expoente is None else f"{texto}e{expoente}"


def mathtext_aproximado(valor):
    """O mesmo valor em MathText: ``2{,}6667`` ou ``1{,}2346 \\times 10^{5}``."""
    mantissa, expoente = decompor_aproximado(valor)
    texto = mantissa.replace(".", "{,}")
    return texto if expoente is None else rf"{texto} \times 10^{{{expoente}}}"


def valor_aproximado(resultado):
    """Valor real a mostrar depois de ``≈``, ou ``None`` se não há o que mostrar.

    A integral indefinida não tem valor. Um resultado exato que já é inteiro ou
    decimal (``Float``) não é repetido.
    """
    if resultado.limite_inferior is None:
        return None
    valor = resultado.resultado
    if resultado.numerico:
        return valor
    if valor.is_Integer or valor.is_Float or not valor.is_number:
        return None
    try:
        aproximado = sp.N(valor, 30)
    except Exception:  # noqa: BLE001 - sem aproximação, fica o valor exato
        return None
    return aproximado if aproximado.is_Float else None


def aviso_resultado(resultado):
    """Texto que acompanha o resultado na tela, ou ``None``."""
    return AVISO_NUMERICO if resultado.numerico else None


def texto_para_copia(resultado):
    """Produz texto simples do resultado sem alterar o valor simbólico."""
    aproximado = valor_aproximado(resultado)
    if resultado.numerico:
        return f"≈ {formatar_aproximado(aproximado)}"
    texto = sp.sstr(resultado.resultado)
    if resultado.limite_inferior is None:
        return f"{texto} + C"
    if aproximado is None:
        return texto
    return f"{texto} ≈ {formatar_aproximado(aproximado)}"


def mathtext_resultado(resultado):
    """Produz notação matemática para a área de resultado."""
    aproximado = valor_aproximado(resultado)
    if resultado.numerico:
        return rf"$\approx {mathtext_aproximado(aproximado)}$"
    expressao = sp.latex(resultado.resultado)
    if resultado.limite_inferior is None:
        expressao += " + C"
    elif aproximado is not None:
        expressao += rf" \approx {mathtext_aproximado(aproximado)}"
    return f"${expressao}$"
