# Histórico de versões

Todas as mudanças relevantes do projeto são registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa [Versionamento Semântico](https://semver.org/lang/pt-BR/): `MAIOR.MENOR.CORREÇÃO`. Enquanto a versão começar com `0.`, a interface e o comportamento ainda podem mudar entre versões menores.

## [Não lançado]

### Adicionado

- Botão **Salvar gráfico…**, ao lado de **Atualizar gráfico**, que grava o gráfico atual em PNG (150 dpi) ou SVG. Fica desabilitado enquanto não há gráfico, e falhas de gravação aparecem numa mensagem de erro, sem fechar a calculadora.

## [0.3.0] - 2026-12-23

### Adicionado

- Na integral definida com resultado exato, o valor aproximado com 5 algarismos significativos aparece junto, como `8/3 ≈ 2,6667`. Resultados inteiros ou já decimais não são repetidos.
- Integral definida sem solução simbólica passa a ser calculada por integração numérica, com o aviso "Sem solução simbólica. Valor numérico aproximado:". Se a integração não convergir, aparece uma mensagem de erro em vez de um número.
- Na integral indefinida, o gráfico mostra também a primitiva F(x) (com C = 0) junto com f(x), em outra cor e com legenda. Quando F não pode ser desenhada, o gráfico mostra só f(x).
- Integrais impróprias: os limites aceitam infinito como `∞`, `inf` ou `oo`, com sinal de menos opcional, como em ∫₁^∞ 1/x² dx = 1. Integrais divergentes mostram "A integral diverge.", a integração numérica também aceita limites infinitos e o gráfico mostra uma faixa finita com o aviso de que a área continua. O menu Exemplos e a janela Ajuda incluem o infinito.
- Botão **Ver passo a passo**, que abre uma janela com as técnicas usadas na resolução (linearidade, regra da potência, substituição, integração por partes, frações parciais, identidades trigonométricas etc.) e a expressão de cada passo. Na integral definida, os passos terminam com F(b) − F(a). O passo a passo é calculado depois do resultado, respeita o **Cancelar** e o limite de 10 segundos, e, se falhar ou demorar, só o botão fica indisponível.

### Alterado

- Integrais definidas divergentes, como `1/x` de `-1` a `1`, mostram "A integral diverge." no lugar de "A integral é divergente ou tem resultado inválido.".

## [0.2.0] - 2026-12-18

### Adicionado

- A tecla Enter em qualquer campo do formulário calcula a integral, como o botão Calcular.
- Menu Exemplos com integrais prontas que preenchem o tipo, a expressão e os limites, sem calcular sozinho.
- Botão **Cancelar**, que interrompe o cálculo em andamento, e limite de 10 segundos por cálculo, com as mensagens "Cálculo cancelado." e "Tempo esgotado".
- Pré-visualização da expressão em notação matemática logo abaixo do campo Expressão, atualizada durante a digitação e ao escolher um exemplo.
- Histórico com os últimos 20 cálculos bem-sucedidos da sessão: clicar num item preenche o formulário sem calcular, e o botão **Limpar histórico** esvazia a lista.
- Menu **Ajuda** com a janela **Como escrever expressões**, que resume a sintaxe, as funções e constantes aceitas e os atalhos, e a janela **Sobre**, com a versão, a licença e o link do repositório. As duas fecham com Esc.

## [0.1.1] - 2026-12-17

### Adicionado

- Arquivo `LICENSE` com a licença MIT.

### Alterado

- Para rodar a partir do código-fonte, basta Python 3.12 ou mais recente, e o `requirements.txt` instala versões fixas das dependências.

### Corrigido

- Os nomes em português `sen`, `tg`, `ln` e `raiz` só são trocados quando formam uma palavra inteira, sem corromper nomes que contenham esses trechos.

### Segurança

- Entradas com `_`, aspas, colchetes, chaves, `;`, `:`, `lambda` ou nomes fora da lista de funções e constantes aceitas são rejeitadas antes da interpretação.

## [0.1.0] - 2026-12-16

Primeira versão pública da Calculadora de Integrais.

### Adicionado

- Interface gráfica em Tkinter com seleção entre integral **indefinida** e **definida**.
- Cálculo simbólico de integrais indefinidas com SymPy, exibindo a constante `+ C`.
- Cálculo de integrais definidas com limites reais e finitos, mantendo o sinal quando os limites são invertidos.
- Tratamento de singularidades integráveis (por exemplo, `1/raiz(x)` de `0` a `1`) e rejeição de integrais divergentes.
- Validação de domínio real na integral definida: intervalos com trechos comprovadamente fora dos reais são rejeitados.
- Entrada em notação próxima da escrita em português: `sen`, `tg`, `ln`, `raiz`, `^`, multiplicação implícita (`2x`). Os nomes em inglês (`sin`, `tan`, `log`, `sqrt`) e `log10` também são aceitos.
- Constantes `pi` e `e` aceitas na expressão e nos limites.
- Resultado em texto, botão **Copiar** e fórmula formatada (LaTeX via Matplotlib).
- Gráfico da função com faixa de `x` ajustável na integral indefinida e região sombreada entre os limites na definida (azul acima do eixo, laranja abaixo).
- Mensagens de erro exibidas junto ao campo que causou o problema.
- Cálculos e gráficos executados fora da thread da interface, para a janela não travar.
- Suíte de 185 testes automatizados com pytest.

### Limitações conhecidas

- A única variável aceita é `x`.
- Algumas integrais não têm solução simbólica e são informadas como "não resolvidas".
- Cálculos pesados podem demorar e ainda não podem ser cancelados.

[Não lançado]: https://github.com/PedroViniciusMD/c2-integral/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/PedroViniciusMD/c2-integral/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/PedroViniciusMD/c2-integral/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/PedroViniciusMD/c2-integral/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/PedroViniciusMD/c2-integral/releases/tag/v0.1.0
