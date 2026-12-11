# Validação local — integrado 1.3.49

O histórico do usuário confirma preenchimento do juiz, seleção de Desbloquear valor, salvamento e parada na verificação do campo de senha. A imagem mostra Confirmar habilitado. A correção remove tanto a localização desse campo quanto a leitura booleana value.length. Não escreve senha. Usa o botão Confirmar da janela Protocolar, aguarda habilitação nativa por até dez segundos com cancelamento cooperativo e só então grava PROTOCOLO_SOLICITADO e clica uma vez.

Se desabilitado, interrompe mantendo RASCUNHO_SALVO, sem declarar protocolo confirmado. Resposta incerta após clique continua impedindo repetição automática. O botão Aprovar Protocolo não é acionado; fase posterior e captura/validação de recibos são preservadas.

## Testes

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_confirmar_sem_acessar_senha test_aprovacao_pendente.AprovacaoPendente.test_duas_ordens_sem_modal_e_sem_aprovacao_final -v`, na pasta desdobramento_sem_transferencia.

6 cenários:

- Campo de senha vazio com Confirmar habilitado.
- Getter do valor da senha lança erro se consultado: fluxo termina sem leitura.
- Modal sem campo de senha.
- Botão inicialmente desabilitado, depois habilitado pelo site.
- Desabilitação permanente impede clique e reenvio do rascunho em nova execução.
- Duas ordens do mesmo processo, PDFs separados, etapa humana final não acionada e ordem não irrisória ignorada.

O teste antigo de senha ausente foi atualizado para testar Confirmar desabilitado; vazio isoladamente não é mais critério de erro do robô. Chromium real, rede e OCR simulados, dados fictícios. Nenhuma ordem real emitida ou credencial real utilizada. Aguarda validação no Sisbajud real.
