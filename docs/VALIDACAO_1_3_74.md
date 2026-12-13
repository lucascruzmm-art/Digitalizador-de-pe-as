# Validação da versão 1.3.74

Correção do preenchimento e da recuperação do editor de observação do integrado. A seleção da 1.3.72 e a confirmação de limpeza da 1.3.73 foram mantidas. A referência global aprovada continua sendo a 1.3.65; esta revisão aguarda validação no SAJ real.

## Diagnóstico

O log recebido registra diversas alterações bem-sucedidas. Nas falhas, a rotina chega a preencher e conferir o texto, mas a leitura direta e a cópia não confirmam o conteúdo completo. Portanto, o registro não comprova falha de localização da janela: a falha comprovada está no preenchimento/conferência. A causa exata da colagem intermitente não pode ser determinada apenas pelo log.

A recuperação tentava fechar o editor com Esc. O editor permanecia aberto nas três tentativas, levando à pausa por indisponibilidade mesmo com o SAJ e o campo visíveis.

## Alterações

O adaptador integrado identifica o campo multilinha visível e editável pela API do Windows, confirma o processo SAJ e o vínculo da janela com a consulta e exige foco no controle antes de enviar texto. Reconhece também formulários Delphi com um dono oculto compartilhado. Outros programas, campos de senha, campos de uma linha, controles somente de leitura e ambiguidade entre campos não são usados.

A primeira tentativa usa a colagem e lê o conteúdo completo do controle por até dois segundos. Se não conferir, fecha o editor pelo botão Fechar, clica Editar no mesmo processo e busca novamente título, janela e controle. Nas novas tentativas escreve o texto Unicode diretamente no controle usando EM_SETSEL/EM_REPLACESEL, com prazo por mensagem, e confere novamente todo o conteúdo. Essa forma gera a notificação de alteração usada pelo formulário para habilitar Salvar. Não usa WM_SETTEXT, que não garante EN_CHANGE em campos multilinha.

Há no máximo três tentativas por observação. Não inicia outra pesquisa entre elas e não repete Limpar/Sim. Controles sem acesso nativo mantêm a rotina anterior de preenchimento visual/conferência por leitura ou cópia; uma falha dessa conferência também pode fechar e reabrir o editor identificado. A área de transferência anterior é restaurada quando disponível; indisponibilidade do clipboard admite escrita direta e não invalida um texto já conferido apenas por falhar sua restauração.

Salvar só é acionado depois da conferência completa, na janela atual do editor. Um handle de uma janela fechada não é reutilizado. Se todas as tentativas falharem, a ação fica pendente; a recuperação fecha o editor pelo botão Fechar e exige preparar a consulta antes do próximo processo. Não marca como concluída uma observação não conferida. Perguntas de descarte, erros, conexão e sessão mantêm o tratamento do supervisor; não há confirmação genérica com Sim.

O monitor permite o editor durante a recuperação no contexto de observação, para a rotina específica fechá-lo. O conteúdo de campos Memo/Rich/Edit não é usado como mensagem de erro pelo monitor. Permanecem a parada de emergência, prazos, preservação de ações confirmadas e pausa quando não for possível restabelecer um contexto conhecido.

## Testes e limites

Passaram **24 testes específicos e os 38 scripts da regressão SAJ**. Os testes específicos cobrem falha pontual, texto parcial, falha persistente, campo já focado, clipboard ocupado, restauração do clipboard, reabertura com novo controle, método visual anterior, identidade do SAJ, dono oculto Delphi, controle encoberto, foco incorreto e mensagens que não podem ser ignoradas na recuperação.

O ensaio em Windows emulado usa outro processo com janelas nativas, campo deslocado e já focado, monitor ativo, falhas de colagem injetadas e botão Fechar funcional sem Esc. Verifica a ordem Fechar → Editar sem nova consulta, texto Unicode com acentos/quebra de linha, notificação EN_CHANGE, gravação na janela reaberta, limite de três tentativas e recuperação integrada que permite a edição seguinte. Consulta e seleção são isoladas nesse ensaio; têm cobertura própria na regressão.

Não houve execução no SAJ real. A compatibilidade com os controles da instalação do usuário precisa ser validada em uso.

## Preservação e publicação

`consulta_saj.py`, os motores SAJ aprovados de base e os motores de relacionamento e desdobramento permanecem idênticos em bytes à 1.3.73. O adaptador novo é usado apenas pelo integrado. Não limpa históricos nem modifica regras financeiras, planilhas de entrada ou ações de outras funções. Manual, logs, capturas e documentos dos processos não fazem parte da publicação.
