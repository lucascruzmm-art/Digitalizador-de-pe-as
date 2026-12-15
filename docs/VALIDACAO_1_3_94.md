# Versão 1.3.94

## Evidência e correção

O log da 1.3.93 mostra consulta única reconhecida, envio do primeiro Espaço e falha ao reencontrar a caixa desmarcada/marcada na mesma linha. Não há etapa nem registro de envio de F12. Na recuperação, a etapa Nova pesquisa é interrompida pelos prazos de três segundos.

A causa exata da aparência no computador do cartório não pode ser confirmada apenas pelo log. O detector global usa tons abaixo de 155 e fundo branco/azul; essas condições são sensíveis a cores de seleção e tema. Foi acrescentada leitura alternativa ancorada exclusivamente na caixa previamente identificada. Confere borda retangular, contraste do símbolo e geometria de tique, inclusive branco sobre azul. Não escolhe outra linha, não confunde apenas o fundo azul com marcação e rejeita sinais de expansão ortogonais.

A seleção conserva a sequência aprovada: Espaço, conferir; só enviar o segundo se a mesma caixa continuar desmarcada. A confirmação retorna imediatamente quando marcada, com limite de 1,5 segundo. O clique alternativo continua condicionado a dois Espaços e estado desmarcado confirmado. F12 permanece depois da confirmação da caixa, com as conferências posteriores do processo preservadas.

O log registra a leitura alternativa e, se inconclusiva, caixa esperada, caixa atual e estado. Não remove verificação de foco ou contexto.

A recuperação específica do Fluxo/abertura do Fluxo permite até dez segundos por tentativa e trinta no total. Demais contextos continuam com orçamento anterior. Uma operação rápida continua retornando assim que concluída.

## Verificação

- 55 scripts de regressão passaram.
- Pixels sintéticos com temas claro, azul e escuro nas escalas 100%, 125%, 150% e 200%.
- Tique branco, caixa branca desmarcada, região sem caixa e caixa colorida sem tique.
- Sinal de expansão branco sobre azul não tratado como seleção.
- Exercício do caminho real de seleção com pixels: primeiro Espaço muda a aparência, caixa marcada reconhecida e nenhum segundo Espaço/clique enviado.
- Consulta de recuperação simulada com cinco segundos concluída na primeira tentativa, sem corte em três segundos.
- Testes anteriores de SubFluxo, foco, seleção, F12, sigilo, liberação, retomada e exportação preservados.

Não houve teste no SAJ real do cartório. Históricos preservados. Referência aprovada 1.3.91. A versão avulsa Minutar não foi alterada.
