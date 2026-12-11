# Validação local — integrado 1.3.48

## Fluxo autorizado e limite

O usuário forneceu imagem com uma etapa separada Aprovar Protocolo e explicou que ela é a aprovação humana final após conferência. O integrado passa encaminhar_aprovacao=True ao motor, sem callback de revisão intermediária. Não há chamada para clicar Aprovar Protocolo; o botão apenas é inspecionado após o encaminhamento. O resultado aguardando não equivale a aprovação final.

Quando o botão está visível, registra PROTOCOLADO_PENDENTE_APROVACAO, gera/valida o recibo e registra RECIBO_SALVO_PENDENTE_APROVACAO. A ordem permanece AGUARDANDO. Quando não está, registra PROTOCOLADO_APROVACAO_NAO_IDENTIFICADA, tenta salvar o recibo e registra RECIBO_SALVO_APROVACAO_NAO_IDENTIFICADA. Depois para o lote para conferência, antes de outro protocolo. Falhas de PDF preservam os bytes de diagnóstico e o diário; retomadas não repetem Salvar/Protocolar/Confirmar.

A seleção de contas, limite pelo total superior, OCR e juízes, conferência de assinatura, senha preenchida pelo navegador e validação de identidade do recibo são preservados. O padrão do motor sem encaminhar_aprovacao=True mantém a revisão intermediária exigida anteriormente.

## Testes

Suíte inicial: `PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_aprovacao_pendente test_campo_acao test_cores_respostas.CoresRespostas -v`.

19 cenários passaram. O cenário de duas ordens encontrou uma falha da fixture: o JavaScript personalizado era restaurado depois da primeira navegação, deixando o segundo formulário com outro nome de juiz esperado. O patch da fixture foi mantido durante todo o teste e o cenário foi repetido isoladamente com sucesso. Não houve alteração do motor entre essas execuções.

20 cenários aprovados no total: duas ordens irrisórias com PDFs separados e uma não irrisória ignorada, nenhum callback de revisão e nenhum clique em Aprovar Protocolo; ausência da etapa salva PDF e impede a próxima ordem; recibo rejeitado retoma sem novo protocolo; estado incerto impede reenvio; padrão legado exige revisão e permite parar; oito regressões do controle Ação e seis de cor/limite/parada.

Chromium real com dados fictícios e rede/OCR simulados. A aprovação final tem contador próprio nas fixtures, conferido como zero. Nenhuma ordem judicial real emitida. O fluxo nativo e o perfil de acesso precisam ser validados no Sisbajud real.
