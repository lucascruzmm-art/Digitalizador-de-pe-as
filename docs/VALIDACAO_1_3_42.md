# Validação local — integrado 1.3.42

Ajuste de selecionar_desbloqueios(): após preencher o nome do juiz, confirma com Enter e sai do campo com Tab. Salvar continua separado e sujeito ao diário persistente. As funções financeiras e a validação do recibo não foram modificadas.

A fixture de navegador exige agora Enter no campo do juiz para habilitar Salvar. O fluxo completo com três contas verdes inclui painel inicialmente fechado e rolagem, ignora a conta cinza e confirma o nome uma vez após preparar todas. Um novo cenário cobre uma única conta verde entre duas contas cinzas. Permanecem os testes de ordens distintas, revisão, cancelamento, retomada de recibo sem repetir protocolo e bloqueio de estado incerto.

Comando: `PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_desbloqueio test_juiz_cabecalho -v`, na pasta desdobramento_sem_transferencia.

Testes com dados fictícios e requisições interceptadas; nenhuma ordem real foi emitida. O vídeo é referência de operação manual, não evidência de execução desta revisão. Vídeo, quadros e dados reais não fazem parte do repositório.

Resultado: 28 testes aprovados (16 de desbloqueio e 12 de leitura do juiz). AST confirma que somente selecionar_desbloqueios() mudou no motor; hashes dos demais módulos confirmam preservação.
