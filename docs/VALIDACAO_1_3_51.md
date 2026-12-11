# Validação local — integrado 1.3.51

## Alterações

- Isolamento de falhas por consulta/processo e por ordem. Registra ocorrência, resumo e diagnóstico; recupera a lista sem ações financeiras antes de continuar. Diário inválido/não gravável, sessão não recuperável e parada do operador interrompem globalmente. Estados incertos não são reenviados.
- RASCUNHO_SALVO não determina sozinho o comportamento: abre endereço específico registrado, confere identidade e comandos nativos. Campos editáveis exigem assinatura atual compatível; Protocolar sem Salvar exige total irrisório, juiz e bancos registrados, resumo de desbloqueio e ausência de transferência. Só o rascunho com salvamento confirmado pode retomar esse envio. Outros estados incertos permanecem sem reenvio.
- Ordens Não enviadas podem ser detalhadas para conferir os comandos. Gerar Recibo é usado como caminho somente de leitura quando já disponível. Sem dados confiáveis, registra pendência.
- Salvar e Protocolar foram separados para retomar rascunho sem novo salvamento. Confirmar segue conforme habilitação nativa, sem acesso à senha. Aprovar Protocolo é apenas inspecionado, nunca clicado.
- Ausência de Aprovar Protocolo não interrompe por si só. Registra pendência de conferência, preservando o fato de que essa etapa não foi identificada no perfil. Não declara aprovação final realizada.
- Observação exata após confirmação e PDF validado: Valor desbloqueado | Recibo Salvo | Pendente de conferência. Preserva classificação e valor na aba Ordens. Recibo inválido não recebe a observação. Recibo existente validado é copiado atomicamente para a pasta atual sem novo protocolo.

## Testes realizados

Comandos na pasta desdobramento_sem_transferencia, com PYTHONPATH=tests:/workspace/work/desdobramento_test_deps:

1. `python -m unittest test_lote_continuo -v`: 10 cenários iniciais aprovados.
2. `python -m unittest test_ocr_juiz test_campo_acao test_cores_respostas.CoresRespostas test_lote_continuo.LoteContinuo.test_erro_campo_registrado_e_proximo_processo_encaminhado test_lote_continuo.LoteContinuo.test_rascunho_protocolar_ativo_nao_salva_outra_vez test_lote_continuo.LoteContinuo.test_sem_botao_aprovacao_salva_e_continua_duas_ordens test_lote_continuo.LoteContinuo.test_confirmar_desabilitado_registra_e_continua test_lote_continuo.LoteContinuo.test_parada_do_operador_continua_prioritaria -v`: 30 verificações aprovadas (inclui repetições após reforço de diagnóstico/inspeção).
3. Cópia de recibo existente para execução atual sem reenvio: um cenário aprovado.
4. Rejeição de rascunho alterado para transferência e regressão da retomada de Protocolar: dois cenários aprovados.

39 cenários distintos aprovados. A suíte nova tem 14 casos: ocorrência de campo e próximo processo; duas ordens sem botão de aprovação; rascunho editável; rascunho salvo com Protocolar; já protocolado só recibo; Não enviada com recibo; tentativa incerta sem repetição; PDF inválido sem anotação falsa e próximo processo; recuperação de sessão impossível; diário inconsistente; Confirmar desabilitado e continuidade; cancelamento; cópia de PDF validado; rejeição de transferência. Somam-se 25 regressões de OCR/controles/cores. A observação também foi conferida no XLSX gerado.

Chromium real com dados fictícios e rede/OCR simulados. Nenhuma ordem judicial real emitida. Não houve acesso ao DOM real do usuário nesta revisão; comandos/formatos não reconhecidos permanecem como ocorrência em vez de serem presumidos. A validação no Sisbajud real permanece pendente.
