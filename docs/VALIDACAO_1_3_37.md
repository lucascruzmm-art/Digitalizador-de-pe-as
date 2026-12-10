# Validação local — integrado 1.3.37

Mudança no relacionamento: avisos transitórios repetem o mesmo documento até quantidade confirmada, com pausas progressivas e fechamento contextual. A cada tentativa se reconstrói a minuta vazia. Excesso de requisições é detectado pelo texto, inclusive em aviso azul, respeitando o intervalo maior informado. Alertas JavaScript são dispensados e tratados como aviso, sem aceitar confirmações de ações. Há cancelamento cooperativo e remoção do listener ao sair.

## Testes executados

- 26 testes: `PYTHONPATH=tests python -m unittest test_fluxo_playwright test_planilhas_e_documentos test_navegador_cdp test_retentativas -v`, em relacionamento_bancario/.
- Nove casos de retentativa: excesso repetido antes de COM RELACIONAMENTO e avanço somente após concluir; mensagens RFB/genéricas/aviso azul sem resposta/alerta nativo antes de certidão válida; intervalo de dois minutos informado pelo site; excesso persistente interrompido pelo operador preservando o próximo processo; cancelamento imediato de pausa de três minutos; pergunta sem fechamento seguro sem aceitar Sim; resposta não numérica; recuperação temporariamente indisponível; saída da rotina interrompida.
- O aviso azul sem tabela usa o prazo real de espera por resposta. As pausas entre retentativas são substituídas por milissegundos no teste, com conferência dos valores de produção. Uma pausa longa é exercitada com cancelamento real em menos de um segundo.
- Quatro scripts gráficos no Windows emulado: test_relacionamento_espera_windows.py, test_relacionamento_integrado_windows.py, test_relacionamento_visual_windows.py e test_desdobramento_integrado_windows.py. Verificam fase no rodapé, ausência de falso resultado durante espera, botão Parar real, retomadas, tempo, exportação e isolamento entre rotinas.
- Mantidas as validações de máscara/documento, quantidade numérica, certidão correspondente, arquivos de entrada, histórico e múltiplos executados. Nenhuma alteração nos motores SAJ ou desdobramento, imagens, iniciadores ou dependências.

As requisições dos testes são interceptadas e usam dados fictícios. Esta revisão não foi executada na sessão real do usuário e aguarda sua validação. A 1.3.36 permanece a referência anterior aprovada.
