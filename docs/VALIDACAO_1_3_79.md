# Versão 1.3.79

O log mostra a liberação seguida de tentativas de Limpar por 30 segundos com Pendências e Prazos do Processo ainda aberta. A dispensa automática estava habilitada somente quando juntada era selecionada, não na liberação isolada. Além disso, a exceção do monitor na recuperação aceitava apenas o título curto Pendências e Prazos, classificando o título completo como inesperado e interrompendo a recuperação.

A dispensa agora é habilitada nas ações dos autos quando transição/Encerrar pendência não está selecionada. Conserva a rotina já existente de ativar o título e enviar Enter, com recurso alternativo pelo botão Fechar. Não seleciona caixas nem confirma encerramento de pendências. Na recuperação, dispensa esse diálogo antes de acessar os autos e restaura o estado da configuração mesmo se houver erro. O monitor aceita também o título completo durante essa recuperação.

Testes simulados verificaram liberação, sigilo e juntada sem transição, preservação da transição selecionada, título completo no monitor em recuperação, fechamento antes de tocar os autos e restauração da configuração. Passaram também 30 testes de continuidade e cenários de repetição de liberação. O ensaio Windows usa diálogo Win32 com Enter ignorado e botão Fechar nativo; não executa ações no SAJ real. Validação do usuário pendente.

Não altera regras financeiras, liberação/Alt+L, limite de tentativas, interface, histórias ou ações já concluídas. Referência aprovada 1.3.75 mantida.
