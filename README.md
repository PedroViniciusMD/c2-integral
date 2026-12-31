# c2-integral

[![CI](https://github.com/PedroViniciusMD/c2-integral/actions/workflows/ci.yml/badge.svg)](https://github.com/PedroViniciusMD/c2-integral/actions/workflows/ci.yml)

Calculadora de integrais em Python com interface gráfica. O projeto recebe uma expressão matemática em função de `x`, calcula sua integral com SymPy e apresenta o resultado e o gráfico da função informada.

**Versão atual:** 0.3.0. As mudanças de cada versão estão no [CHANGELOG](CHANGELOG.md).

## 1. Objetivo e funcionalidades

O projeto tem finalidade acadêmica: facilitar a experimentação com integrais definidas e indefinidas por meio de entradas próximas da escrita matemática habitual.

- Calcula integrais indefinidas e apresenta a constante de integração `+ C` na interface.
- Calcula integrais definidas entre limites reais, inclusive quando a ordem dos limites é invertida, e integrais impróprias com limites infinitos (`∞`, `inf` ou `oo`).
- Exibe o resultado em texto, permite copiá-lo e, quando possível, mostra a fórmula formatada. Na integral definida, mostra também o valor aproximado, como `8/3 ≈ 2,6667`.
- Quando não há solução simbólica para uma integral definida, calcula um valor numérico aproximado.
- Desenha a função original e, nas integrais indefinidas, também a primitiva F(x); nas integrais definidas, destaca a região entre os limites.
- Mostra o passo a passo da resolução, com a técnica usada em cada passo (substituição, integração por partes, frações parciais e outras).
- Informa erros de entrada, de domínio, de integrais divergentes (**A integral diverge.**) e de integrais indefinidas não resolvidas simbolicamente.

## 2. Download

O aplicativo pronto para uso está na página da [release v0.3.0](https://github.com/PedroViniciusMD/c2-integral/releases/tag/v0.3.0). Não é preciso instalar Python.

| Sistema | Arquivo |
|---|---|
| macOS (Apple Silicon) | `calculadora-integrais-v0.3.0-macos-arm64.zip` |
| Windows | `calculadora-integrais-v0.3.0-windows.zip` |
| Linux | `calculadora-integrais-v0.3.0-linux.tar.gz` |

Baixe o arquivo do seu sistema, descompacte e abra o aplicativo. A primeira abertura pode levar alguns segundos a mais.

O aplicativo não é assinado digitalmente, então o sistema pode exibir um aviso na primeira abertura:

- **macOS:** clique com o botão direito no app → **Abrir** → **Abrir**. Em versões recentes, pode ser preciso ir em **Ajustes do Sistema → Privacidade e Segurança** e clicar em **Abrir Mesmo Assim**.
- **Windows:** em "O Windows protegeu o computador", clique em **Mais informações** → **Executar assim mesmo**.

Para rodar a partir do código-fonte, siga as seções abaixo.

## 3. Pré-requisitos

- Python 3.12 ou mais recente e um ambiente capaz de abrir janelas gráficas Tkinter.

## 4. Instalação e ambiente virtual

Abra um terminal na raiz do projeto, onde estão `main.py` e `requirements.txt`.

No macOS ou Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

No Windows, com PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 5. Como executar a interface gráfica

Com o ambiente virtual ativo e a partir da raiz do projeto:

```bash
python main.py
```

O comando abre a janela **Calculadora de integrais**. A opção **Indefinida** é selecionada ao iniciar.

## 6. Como utilizar a calculadora

### Integral indefinida

1. Selecione **Indefinida**.
2. No campo **Expressão**, digite `x^2`.
3. Clique em **Calcular**. O resultado textual será `x**3/3 + C`.

Esse exemplo corresponde a ∫x² dx = x³/3 + C. O botão **Copiar** copia o resultado textual. A faixa inicial do gráfico vai de `-10` a `10`; para alterá-la, preencha os dois campos de **Faixa de x** e clique em **Atualizar gráfico**. O extremo esquerdo deve ser menor que o direito.

Outro exemplo: ao digitar `sen(x)` no campo **Expressão**, o resultado textual será `-cos(x) + C`.

Na integral indefinida, o gráfico mostra a função digitada, f(x), em azul, e a primitiva calculada, F(x), em vermelho. Como a primitiva é definida a menos de uma constante, o gráfico usa C = 0, e a legenda indica `f(x)` e `F(x) (C = 0)`. Nos pontos em que F não existe ou não é real (por exemplo, `ln(x)` para x ≤ 0), a curva de F é interrompida. Se a primitiva usar funções que não podem ser avaliadas numericamente (como `Si(x)`, a primitiva de `sen(x)/x`), o gráfico mostra só f(x).

### Integral definida

1. Selecione **Definida**. Os campos dos limites serão exibidos.
2. Em **Expressão**, digite `x^2`.
3. Em **Limite inferior**, digite `0`; em **Limite superior**, digite `2`.
4. Clique em **Calcular**. O resultado textual será `8/3 ≈ 2,6667`.

Esse exemplo corresponde a ∫₀² x² dx = 8/3. A ordem dos limites é mantida no cálculo: com os mesmos campos preenchidos como `2` e `0`, respectivamente, o resultado será `-8/3 ≈ -2,6667`.

Para experimentar uma singularidade integrável, informe **Expressão** `1/raiz(x)`, **Limite inferior** `0` e **Limite superior** `1`. O resultado será `2`.

#### Limites infinitos (integrais impróprias)

Os campos de limite aceitam o infinito escrito como `∞`, `inf` ou `oo`, com sinal de menos opcional para −∞ (`-∞`, `-inf` ou `-oo`). Por exemplo:

- **Expressão** `1/x^2`, **Limite inferior** `1` e **Limite superior** `∞` dá `1`, que corresponde a ∫₁^∞ 1/x² dx = 1.
- **Expressão** `e^(-x^2)`, **Limite inferior** `-∞` e **Limite superior** `∞` dá `sqrt(pi) ≈ 1,7725`, que corresponde a ∫ de −∞ a ∞ de e^(−x²) dx = √π.

Limites invertidos também valem: de `∞` a `1`, a mesma integral dá `-1`. Se a integral não converge, como `1/x` de `1` a `∞` ou `sen(x)` de `0` a `∞`, aparece a mensagem **A integral diverge.** Sem solução simbólica, a integração numérica também aceita limites infinitos: `x^(-x)` de `1` a `∞` dá `≈ 0,70417`.

O infinito só vale nos limites: na expressão, ele é rejeitado com uma mensagem própria. O gráfico mostra uma faixa finita a partir do limite finito (de −10 a 10 quando os dois limites são infinitos), e o texto **a área continua até +∞ →** (ou **← a área continua até −∞**) lembra que a região sombreada segue além da borda.

#### Valor aproximado

Quando o resultado exato não é um número inteiro, a calculadora acrescenta o valor aproximado depois de `≈`, com **5 algarismos significativos** e vírgula decimal. Por exemplo, `e^(x^2)` de `0` a `1` dá `sqrt(pi)*erfi(1)/2 ≈ 1,4627`, e `x` de `0` a `1/3` dá `1/18 ≈ 0,055556`. Valores menores que 0,0001 ou a partir de 100000, em módulo, aparecem em notação científica: `1,2346e5` no texto e 1,2346 × 10⁵ na fórmula. Resultados inteiros ou já decimais não são repetidos.

#### Integral sem solução simbólica

Se o SymPy não encontra a integral definida, a calculadora faz a integração numérica e mostra **Sem solução simbólica. Valor numérico aproximado:** acima do resultado. Por exemplo, `x^x` de `0` a `1` dá `≈ 0,78343`, e `e^(x^x)` de `0` a `1` dá `≈ 2,1975`. Esse cálculo também respeita o botão **Cancelar** e o limite de 10 segundos. Se a integração numérica não convergir, como em `x^x/sen(x)` de `0` a `1`, que é divergente, aparece uma mensagem de erro em vez de um número.

### Passo a passo

Depois de um cálculo bem-sucedido, o botão **Ver passo a passo**, ao lado de **Copiar**, abre uma janela com a resolução. Cada passo diz a técnica usada e mostra a expressão em notação matemática; os cálculos auxiliares (como a integral de cada termo de uma soma) aparecem recuados abaixo do passo que os criou. Por exemplo, para a integral indefinida de `x*e^x`, a janela mostra:

1. **Integração por partes com u = x e dv = exp(x) dx**: u = x, dv = eˣ dx
2. **Calculando v = ∫ dv**: v = ∫ eˣ dx = eˣ
   - **Integral da exponencial**: ∫ eˣ dx = eˣ
3. **Aplicando ∫ u dv = u·v − ∫ v du**: ∫ x·eˣ dx = x·eˣ − ∫ eˣ dx
   - **Integral da exponencial**: ∫ eˣ dx = eˣ
4. **Resultado, somando a constante de integração C**: ∫ x·eˣ dx = x·eˣ − eˣ + C

Outras técnicas que aparecem: linearidade (`3x^2 + 2x`), substituição u = ... com du (`x*cos(x^2)`), frações parciais (`1/(x^2 - 1)`) e identidade trigonométrica (`sen(x)^2`). Na integral definida, os passos mostram a primitiva F(x) e terminam com o Teorema Fundamental do Cálculo, F(b) − F(a): para `x^2` de `0` a `2`, o último passo é ∫₀² x² dx = F(b) − F(a) = 8/3 − 0 = 8/3.

O passo a passo vem do SymPy, que pode chegar à primitiva por um caminho diferente do cálculo principal; por isso a expressão final dos passos pode ter outra forma, equivalente, como `x*exp(x) - exp(x)` em vez de `(x - 1)*exp(x)`. Quando o SymPy não conhece uma técnica para a integral, ou quando o resultado é só numérico, a janela mostra **Passo a passo indisponível para esta integral**.

O passo a passo é calculado logo depois do resultado, enquanto a calculadora ainda mostra **Calculando...**. Ele também respeita o botão **Cancelar** (aparece **Passo a passo cancelado.**) e o limite de 10 segundos. Se for cancelado, demorar demais ou falhar, o resultado continua na tela e só o botão **Ver passo a passo** fica indisponível. A janela fecha com **Esc**, com o botão **Fechar** ou pelo X.

### Salvar o gráfico

Com o gráfico na tela, o botão **Salvar gráfico…**, ao lado de **Atualizar gráfico**, abre a janela de salvar arquivo com o nome sugerido `grafico-integral.png`. Escolha o tipo **Imagem PNG** (imagem com 150 dpi) ou **Imagem SVG** (vetorial, boa para trabalhos e slides); o formato segue a extensão do nome do arquivo, e sem extensão o gráfico é salvo em PNG. Na integral definida, em que a faixa de x não aparece, o botão fica sozinho acima do gráfico.

O botão fica desabilitado enquanto não há gráfico: antes do primeiro cálculo, durante um novo cálculo, depois de editar a expressão, os limites ou a faixa e quando o gráfico não pode ser mostrado. Fechar a janela de salvar sem confirmar não grava nada. Se o arquivo não puder ser gravado (pasta sem permissão, disco cheio) ou a extensão não for `.png` nem `.svg`, aparece uma mensagem de erro e a calculadora continua aberta.

### Pré-visualização da expressão

Enquanto você digita no campo **Expressão**, a calculadora mostra logo abaixo dele a expressão em notação matemática. Por exemplo, `1/raiz(x)` aparece como a fração 1 sobre √x. A prévia é atualizada quando você para de digitar por um instante, e também quando um exemplo do menu **Exemplos** preenche o campo.

Se a expressão estiver vazia, incompleta (como `sen(x`) ou inválida, a prévia fica em branco, sem mensagem de erro. Os erros continuam aparecendo só ao clicar em **Calcular**. A prévia mostra a expressão como foi digitada, sem simplificar: `2x + 3x` aparece como 2x + 3x, e não como 5x.

### Tecla Enter

Em vez de clicar em **Calcular**, você pode pressionar **Enter** em qualquer campo do formulário (**Expressão**, **Limite inferior** ou **Limite superior**).

### Menu Exemplos

O menu **Exemplos** traz integrais prontas, indefinidas, definidas e impróprias, como `x*ln(x)`, `sen(x)` de `0` a `pi`, `1/raiz(x)` de `0` a `1` e `1/x^2` de `1` a `∞`. Ao escolher um exemplo, a calculadora seleciona o tipo da integral e preenche a expressão e os limites, substituindo o que estava digitado. O cálculo não começa sozinho: confira ou edite os campos e clique em **Calcular** ou pressione **Enter**.

### Cancelar um cálculo demorado

Enquanto a calculadora mostra **Calculando...**, o botão **Cancelar** fica habilitado. Ao clicar nele, o cálculo é interrompido e a área de mensagens mostra **Cálculo cancelado.** Clicar em **Calcular** de novo, editar a expressão ou os limites, trocar o tipo de integral ou fechar a janela também interrompem o cálculo em andamento.

Cada cálculo tem um limite de 10 segundos. Se passar disso, ele é interrompido e a mensagem **Tempo esgotado: o cálculo passou de 10 s e foi interrompido.** aparece. Por exemplo, `e^(x^2)*sen(x)*ln(x)` pode atingir esse limite, conforme o computador.

### Histórico

A lista **Histórico**, à direita, guarda os últimos 20 cálculos feitos com sucesso nesta sessão, do mais recente para o mais antigo, cada um com a expressão, os limites e o resultado. Calcular de novo a mesma integral logo em seguida não repete o item, e cálculos com erro, cancelados ou interrompidos por tempo esgotado não entram na lista. Ao clicar num item, a calculadora preenche o tipo, a expressão e os limites, como no menu **Exemplos**, sem calcular sozinha. O botão **Limpar histórico** esvazia a lista. O histórico não é salvo: ele some ao fechar a calculadora.

### Menu Ajuda

O menu **Ajuda** tem dois itens:

- **Como escrever expressões** abre uma janela com o resumo da sintaxe: a variável `x`, as operações (inclusive `^` e a multiplicação implícita, como `2x`), as funções e constantes aceitas, o infinito nos limites e os atalhos e recursos da calculadora (Enter, Cancelar e o limite de tempo, Exemplos, pré-visualização, passo a passo e histórico). É a mesma informação do [dicionário de entradas](#7-dicionário-de-entradas-matemáticas) abaixo.
- **Sobre** mostra o nome do aplicativo, a versão instalada, a licença e o link do repositório no GitHub, que abre no navegador ao ser clicado.

As duas janelas fecham com **Esc**, com o botão **Fechar** ou pelo X da janela. Enquanto uma delas estiver aberta, a janela principal não recebe cliques nem teclas, mas um cálculo em andamento continua e o resultado aparece normalmente.

## 7. Dicionário de entradas matemáticas

Digite as expressões no campo **Expressão** usando as formas abaixo. Os exemplos da última coluna podem ser copiados diretamente para a calculadora. A coluna de notação convencional serve para leitura; use a coluna de sintaxe para digitar.

| Operação ou função matemática | Notação matemática convencional | Sintaxe aceita pela calculadora | Exemplo de entrada |
|---|---|---|---|
| Potenciação | x² | `x**2`, `x^2` ou `xˆ2` | `x^2 + 1` |
| Multiplicação | 2x | `2x` ou `2*x` | `2x + 3` |
| Raiz quadrada | √x | `raiz(x)` ou `sqrt(x)` | `raiz(x^2 + 4)` |
| Seno | sen(x) | `sen(x)` ou `sin(x)` | `2*sen(x)` |
| Cosseno | cos(x) | `cos(x)` | `cos(x) + 1` |
| Tangente | tg(x) | `tg(x)` ou `tan(x)` | `tg(x)` |
| Logaritmo natural | ln(x) | `ln(x)` ou `log(x)` | `ln(x)` |
| Logaritmo na base 10 | log₁₀(x) | `log10(x)` | `log10(x)` |
| Exponencial de base e | eˣ | `e^x` ou `e**x` | `e^x + e^(-x)` |
| Constante π | π | `pi` | `pi*x` |
| Constante e | e | `e` | `e*x` |
| Frações | ½, ¾ | `1/2`, `3/4` | `x^(1/2) + 3/4` |
| Números decimais | 0,5 | `0.5` (com ponto) | `0.5x + 1.25` |
| Expressão composta | (x + 1)(2x − 1) | Parênteses e `*`; `2x` também é aceito | `(x+1)*(2x-1)` |
| Infinito (só nos limites) | ∞, −∞ | `∞`, `inf` ou `oo`; `-∞`, `-inf` ou `-oo` | Limite superior `∞` |

Letras maiúsculas e minúsculas são equivalentes: `SEN(X)` é o mesmo que `sen(x)`. O mesmo resumo pode ser consultado na calculadora, em **Ajuda → Como escrever expressões**.

Os mesmos formatos de números e constantes podem ser usados nos campos de limite, por exemplo `1/2`, `pi` e `raiz(2)`, além do infinito: `∞`, `inf` ou `oo`, com `-` na frente para −∞. Os limites precisam representar números reais ou ±∞, sem a variável `x`. O infinito não pode aparecer no campo **Expressão**.

### Limitações conhecidas

- A única variável matemática permitida nas expressões é `x`. Outras variáveis são rejeitadas na validação.
- Uma expressão vazia ou malformada gera erro. O cálculo simbólico também pode não encontrar uma antiderivada para certas expressões; na integral indefinida isso gera erro.
- Na integral definida sem solução simbólica, o resultado é só numérico e aproximado (5 algarismos significativos). A integração numérica pode não convergir em integrandos muito oscilantes, como `x^x*sen(1/x)` de `0` a `1`, e então mostra erro em vez de um número.
- Integrais definidas em trechos comprovadamente fora do domínio real são rejeitadas. Singularidades integráveis podem ser calculadas; integrais divergentes são rejeitadas.
- A faixa de visualização da integral indefinida aceita só números reais finitos, e o extremo esquerdo deve ser menor que o direito.
- Com limite infinito, o gráfico mostra só uma faixa finita; a área além da borda não é desenhada. Se o intervalo infinito tiver infinitas singularidades, como `tg(x)` de `0` a `∞`, a calculadora não consegue verificar a convergência e mostra erro.
- Cálculos que passam de 10 segundos são interrompidos com a mensagem de tempo esgotado, mesmo que o SymPy conseguisse terminá-los com mais tempo.


## Testes automatizados

Com o ambiente virtual ativo e na raiz do projeto, execute:

```bash
python -m pytest -v
```

Os testes ficam em `tests/` e cobrem a interpretação das entradas, os cálculos, as validações feitas pelo fluxo da interface, a janela e os gráficos. O comando também pode ser executado como `python3 -m pytest -v` quando `python3` aponta para o ambiente desejado.

## Licença

Este projeto é distribuído sob a licença MIT. [`LICENSE`](LICENSE)
