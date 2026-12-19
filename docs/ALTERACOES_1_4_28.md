# Robô Sisbajud 1.4.28

Com Juntada selecionada junto de Retirar sigilo e/ou Liberar peças, o robô aproveita a própria Digitalização: junta e salva o PDF, atualiza a árvore, confere petições e decisão e libera documentos, usando os procedimentos existentes de árvore, cadastro, cadeado e assinatura. Não fecha a Digitalização para passar pelo Fluxo/F12 entre essas ações.

- Com Observação: fecha a página documental após liberar e consulta para alterar a observação.
- Sem Observação: Limpar na própria Digitalização prepara o próximo processo.
- Sem Juntada: mantém o caminho pelos Autos.
- Falha no caminho conjunto: fecha páginas conhecidas, reabre a navegação e retoma pelo caminho dos Autos na ação pendente, sem repetir o PDF já concluído.

## Recuperação do mesmo processo

Até duas reconstruções de navegação por processo, em lugar das três estratégias limitadas globalmente a dez segundos. Cada tela conserva esperas próprias. O robô preserva checkpoints e retiradas já salvas. Se as tentativas se esgotarem, pausa na linha e o botão Continuar retoma as ações pendentes.

Importação parcial, gravação ou assinatura sem confirmação não são repetidas automaticamente. A incerteza acompanha o checkpoint da sessão e exige conferência antes da repetição. Não há nova leitura numérica obrigatória após F12: a página e sua árvore continuam sendo a confirmação da abertura; o cadastro de petições mantém sua própria validação de processo.

O fechamento da Digitalização passa a comprovar o encerramento da janela nativa, inclusive com rodapé fora da tela.

Verificação: testes de combinações, checkpoints, duas recuperações, preservação de PDF e assinaturas, simulações Windows e instalação pelo GitHub Actions. A equivalência das ações na Digitalização precisa ser validada no SAJ real do cartório; nenhum sistema judicial real é acessado pelos testes.
