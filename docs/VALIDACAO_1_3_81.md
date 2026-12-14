# Versão 1.3.81

O log recebido mostra casos sem tratamento de diálogo seguidos do timeout da confirmação dos autos. A constatação de ausência é resultado normal, com anotação Não havia pendência de transição de fila.

No modo isolado, depois da breve abertura já existente (dois segundos), verifica uma página de autos reconhecida, o campo Processo acessível e pertencente ao contêiner e faz uma conferência final de pendências. Se não houver janela/ação pendente, registra a ausência como concluída e retorna ao fluxo de Nova pesquisa, sem esperar os 20 segundos da conferência do número nos autos. Não introduz espera adicional de cinco segundos. A página inacessível, não reconhecida ou obstruída não é tratada como ausência. Se uma janela surgir na última conferência, usa o tratamento normal antes de decidir.

Também padroniza o texto da ausência nos resumos de transição. O reconhecimento de uma janela sem a pendência alvo já continua sendo resultado normal.

Testes simulados cobrem ausência, página/campo indisponíveis, obstrução, janela tardia, modos combinados, caminho real do método após F12 com saída sem insistir no CNJ, texto do resultado, trabalho ausente e 30 testes de continuidade. Sem execução no SAJ real. Interface, históricos, motores financeiros e referência aprovada 1.3.79 preservados.
