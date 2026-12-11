# Validação local — versão 1.3.55

## Referência e alteração

O usuário aprovou o desbloqueio da 1.3.54 e forneceu imagens da etapa de transferência. O campo real é Agência para depósito, no modal Dados para Depósito Judicial (Transferência). Após preencher 1897 e confirmar, a janela fecha e a minuta apresenta Protocolar ativo, sem repetir Salvar. O relatório da 1.3.54 confirmava que o juiz era identificado e Transferir valor era selecionado; a falha ocorria na procura da janela pelo rótulo antigo Conta judicial.

- Modal reconhecido por título, com suporte ao wrapper role=dialog e host mat-dialog-container sem duplicar o alvo. Campo Agência para depósito localizado por rótulo ou placeholder, restrito ao modal; não altera agência de outros elementos da página. Preenche 1897 e dá Tab, confere o valor e espera Confirmar habilitado.
- Confirmar é localizado dentro da janela de depósito; não se confunde com a confirmação de protocolo. Não altera titular, tipo de crédito nem instituição financeira já preenchidos pelo site.
- Dados da ordem/contas são revalidados antes da janela, pois a confirmação pode salvar a minuta e recolher os painéis. Diário grava SALVAMENTO_SOLICITADO antes de Confirmar depósito. Apenas após observar fechamento, identidade e Protocolar ativo registra confirmação vinculada a processo/protocolo/assinatura/URL/agência.
- Se Protocolar já está visível após a confirmação comprovada, grava RASCUNHO_SALVO e chama o protocolo sem clicar Salvar novamente. Mantém a forma anterior para campos diretos já suportados. A propriedade legada conta_judicial=1897 permanece nas assinaturas para compatibilidade; representa o destino definido pela agência nesta etapa.
- Página após o depósito não precisa repetir a agência: permite usar a confirmação efetivamente observada na mesma ordem, preservada no diário. Valor divergente em campo/resumo atual prevalece sobre essa confirmação e impede protocolo. Prova de outra ordem/assinatura/URL não é aceita.
- Na retomada de transferência com painéis recolhidos, abre as instituições registradas antes de conferir a dívida nas linhas visíveis. Não presume dívida nem flexibiliza faixa de parcial/integral sem excesso.
- Fluxo posterior Protocolar/Confirmar/Gerar Recibo/PDF continua o anterior. Aprovar Protocolo nunca é clicado. Resposta incerta de depósito ou protocolo não é repetida. Pendência de depósito tem mensagem curta.

## Testes

39 cenários distintos aprovados em Chromium com rede interceptada e dados fictícios:

- 10 casos na suíte test_deposito_agencia: fluxo completo por agência 1897 sem novo Salvar, habilitação tardia, botão desabilitado, registro antes da confirmação, retomada com bancos recolhidos, recibo recuperado sem repetição, prova de outra ordem recusada, resumo divergente, texto curto e resposta incerta de depósito sem repetição.
- Nove regressões do formato protocolizado por, incluindo desbloqueio e transferência com texto nativo.
- Cinco casos de compatibilidade com campos diretos/modal anteriores.
- Quinze regressões de lote contínuo, OCR/campo indisponível, rascunhos, protocolo incerto, PDFs, parada manual e diário.

A fixture de retomada foi ajustada para representar a abertura direta da página já salva no servidor; o caso foi repetido com ambos os bancos recolhidos. Não houve clique em Aprovar Protocolo nos fluxos financeiros simulados. Logs locais ficam fora do pacote: integrado1355_agencia.log, integrado1355_retomada.log, integrado1355_texto_deposito.log, integrado1355_deposito_incerto.log e integrado1355_regressoes.log.

Não houve emissão de ordem real nem navegação na sessão do usuário. A janela foi reconstruída a partir da referência visual; a execução real da transferência aguarda validação do usuário. O motor avulso Resultado, relacionamento, rotinas SAJ, cadastro de juízes, reconhecimento aprovado e imagens foram preservados byte a byte, salvo versões/documentação e os pontos relacionados à transferência descritos acima. Compilação e integridade do ZIP conferidas no empacotamento.
