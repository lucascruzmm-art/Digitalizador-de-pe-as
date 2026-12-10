# Validação local — integrado 1.3.44

## Alterações

- juiz_da_ordem(): lê a coluna Juiz Solicitante nas tabelas dos painéis verdes identificados, pelo título da coluna. Usa a última linha de resposta, remove protocolado por/assessor e normaliza quebras de linha com extrair_juiz(). Não lê juiz de conta cinza. Juízes diferentes nas contas verdes ou célula presente mas ilegível impedem envio. Somente ausência da coluna permite a alternativa do cabeçalho.
- criar_plano(): utiliza essa leitura para formar o plano a revisar.
- selecionar_desbloqueios(): preenche e confirma primeiro o juiz, depois rola até o campo Ação de cada conta verde e escolhe exatamente Desbloquear valor. Mantém conferência das seleções, valores preenchidos automaticamente e assinatura do plano após preparação.
- Histórico com juiz identificado, quantidade de contas e etapas de seleção. Nenhuma mudança nas funções de Salvar/Protocolar, senha, diário, validação ou captura dos recibos.

## Verificação

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_desbloqueio test_juiz_cabecalho -v`, na pasta desdobramento_sem_transferencia/.

Novo cenário completo: cabeçalho sem juiz, juiz nas duas contas verdes, conta cinza com outro juiz (recolhida e ignorada), nome com protocolado por e assessor, autocomplete e menus mat-select/role combobox com opções em overlay. A fixture exige juiz confirmado antes de escolher a ação; valida duas seleções de Desbloquear valor e um único protocolo/recibo. Cenários adicionais impedem envio quando há juízes divergentes ou célula do juiz vazia.

Permanecem os testes de alternativa no cabeçalho, Enter, limiar pelo total superior, contas múltiplas, ordens distintas, interrupção e retomada sem repetir protocolo.

Dados fictícios e rede interceptada. Não houve emissão de ordem real, acesso ao navegador do usuário ou inspeção do DOM real do Sisbajud. Capturas do usuário são referência visual; não foram publicadas.

Resultado: 34 cenários aprovados: 33 regressões na suíte e o cenário novo de menu Material aprovado em execução isolada após corrigir a fixture (referência ao select removido). O único erro da execução inicial era dessa fixture; o motor não foi alterado entre essas execuções. Hashes confirmam preservação dos demais módulos.
