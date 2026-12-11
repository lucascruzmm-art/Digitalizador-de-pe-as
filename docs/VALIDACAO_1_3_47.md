# Validação local — integrado 1.3.47

## Evidência

Histórico do usuário: motor 1.3.46, identidade da ordem, total R$ 1,30/IRRISÓRIO e erro Ação da conta bancária com zero alvos visíveis. O ponto é campo_acao(), chamado pela coleta de contas antes de executar OCR. A imagem mostra o campo; não foi possível inspecionar o DOM real. A variante Material legada e a ausência de nome acessível são hipóteses de estrutura tratadas pela correção, não diagnóstico comprovado do HTML real.

## Alteração

campo_acao(): considera combobox/listbox nomeados Ação, campos Material e, por último, um único host de seleção compatível sem rótulo no próprio painel. Exclui painéis filhos, controles de outra finalidade e candidatos duplicados por aninhamento. Não escolhe por posição. Erros geram ConferenciaNecessaria, incluindo captura de diagnóstico pelo serviço existente.

selecionar_desbloqueios(): a conferência final alcança também hosts Material/listbox sem rótulo, em vez de apenas combobox com nome Ação. Cada campo revisado continua sendo conferido imediatamente após escolher Desbloquear valor. Nenhuma alteração nas funções financeiras, OCR ou seis nomes.

## Testes

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_campo_acao test_cores_respostas.CoresRespostas -v` na pasta desdobramento_sem_transferencia.

14 testes: listbox Material sem nome acessível; mat-select com aria-label sem role; host aninhado; select rotulado; rejeição de finalidade diferente, dois candidatos e painel filho; fluxo completo com OCR simulado e dois menus Material legados, juiz confirmado antes da ação, protocolo único e recibo; seis regressões de cores/parada e limites do total.

Chromium real, dados fictícios, rede e OCR simulados. Nenhuma ordem real emitida. Aguarda validação no Windows/Sisbajud do usuário.
