# Validação local — integrado 1.3.50

O histórico do usuário mostrou que uma ordem Não enviada era ignorada corretamente, mas outra com diário RASCUNHO_SALVO interrompia todo o lote ao tentar retomar recibo. O pedido é continuar o lote, sem ficar bloqueado nesse rascunho.

A alteração trata RASCUNHO_SALVO antes de retomar_recibo(): marca a ordem AGUARDANDO, informa o motivo, preserva o registro e chega ao fluxo comum de atualização/continuidade. Não chama Salvar/Protocolar/Confirmar para a ordem existente, não apaga histórico nem declara conclusão ou recibo. Outros estados incertos permanecem bloqueando reenvio. Nenhuma alteração no processamento de novas ordens elegíveis.

## Testes

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_rascunho_continuar test_aprovacao_pendente.AprovacaoPendente.test_estado_incerto_nao_e_reenviado -v`, na pasta desdobramento_sem_transferencia.

4 testes aprovados:

- Ordem Não enviada com RASCUNHO_SALVO fica pendente; próximo processo elegível é encaminhado e recebe PDF.
- Próxima ordem do mesmo processo é consultada independentemente e salva com sufixo correto; primeira ordem permanece sem reenvio.
- Lote só com rascunho termina com pendências, sem erro, OCR, Salvar ou Confirmar; registro do diário idêntico ao inicial.
- Estado incerto PREPARACAO_VALIDADA não é reenviado.

Os testes de botão Confirmar desabilitado foram ajustados para a nova expectativa de pendência no segundo início, mantendo zero confirmações e um único salvamento. Os cenários novos conferem igualdade do registro do rascunho antes/depois, contadores de submissão e zero cliques em Aprovar Protocolo.

Chromium real com dados fictícios; rede e OCR simulados. Nenhuma ordem judicial real emitida. A verificação na página real permanece pendente.
