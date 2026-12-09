# Interface 1.3.33 — verificação

Data: 09/12/2026. Base: versão 1.3.32 validada, código `477d2cbb962fe3e49c20109c595bd0703fcff129`, aprovação `fd6a4c44d1b69c30eb69df1005832fc54c2ebe8e`.

**Aprovada pelo usuário em 09/12/2026:** “Versão aprovada.” Código aprovado: `f07dfb140edeffd397a726b2a262d857d1224c81`. A 1.3.33 passa a ser a referência estável; este registro preserva código, imagens e calibrações.

## Entrega

A prévia aprovada foi implementada no aplicativo Tk: Funções, ROTINA SAJ com cinco funções e ROTINA SISBAJUD com três robôs, sem números, ícones à esquerda, caixas à direita e subopções verticais. Os ícones seguem a mesma biblioteca Lucide do aplicativo; documento simples, documento com mais e árvore de relacionamentos completam a referência. A licença ISC está preservada e os ícones são embutidos no código.

O cabeçalho do grupo pode alternar todas as suas subopções. Petições e Decisão continuam independentes. Transição de fila mantém a ligação com a ação original. Todas permanece indisponível e não é exibida na nova apresentação. As três opções Sisbajud podem ser selecionadas na interface, mas Conferir/Iniciar exige sua desmarcação enquanto os motores não forem integrados. Não há execução falsa ou troca silenciosa para as funções SAJ.

Tabela, edição, métricas, retomada e relatórios mantêm seus controles reais. A lateral dispõe de rolagem quando a altura da janela exigir. A captura em 1366×768 foi produzida a partir da aplicação real em Windows emulado, com dados ilustrativos somente no script de captura; o programa distribuído abre com a lista real do usuário.

## Verificações executadas

- 39 scripts locais de regressão passaram.
- Comparação AST verificou que 30 funções/classes fora das classes Aplicativo permaneceram idênticas, incluindo motores, leitura da planilha, formatação de resultados e métricas.
- Seis scripts gráficos passaram no Windows emulado: test_rotinas_interface_windows.py, test_interface_acoes.py, test_interface_visual_windows.py, test_retomada_edicao_windows.py, test_interface_observacao_windows.py e test_resultado_exportacao_windows.py.
- Novo teste de rotinas: dois grupos, ausência de numeração e EM BREVE visível, oito ícones, caixas à direita, pais/filhos independentes, cliques nos títulos, bloqueio de funções sem motor, controles inativos durante execução e rolagem para alcançar botões em 1366×768, 1280×720 e 1000×680.
- Compilação Python, SHA256 e comparação da árvore publicada. Motores avulsos, imagens, calibrações e desdobrar_ordens preservados.

O usuário aprovou o layout projetado e posteriormente a versão 1.3.33 implementada. Esta passa a ser a última versão aprovada no fluxo testado. Os motores Sisbajud serão conectados em etapa posterior, a partir dos robôs fornecidos pelo usuário.
