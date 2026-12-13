# Validação da versão 1.3.73

Correção do monitor na confirmação de limpeza da observação. Preserva a seleção da 1.3.72, confirmada pelo usuário. A referência aprovada global permanece 1.3.65; o fluxo completo desta revisão aguarda validação no SAJ real.

## Diagnóstico e correção

O log recebido registra dois Espaços e caixa marcada. Em seguida, chega a Limpar e a confirmar limpeza, mas o monitor registra “Janela inesperada identificada | Confirmação |” com texto nativo vazio. A rotina é interrompida e a recuperação prepara outro processo, antes de concluir a alteração.

O reconhecimento da janela esperada exigia a palavra LIMPEZA no texto nativo na etapa confirmar limpeza. O SAJ pode desenhar a pergunta sem expor esse texto aos controles do Windows. Por isso o monitor classificava a própria confirmação da rotina como desconhecida.

A regra agora reconhece a janela Confirmação com texto vazio ou apenas o título repetido **somente nas etapas exatas limpar observação anterior e confirmar limpeza**. Continua reconhecendo o texto legível da pergunta de limpeza. Mensagens com erro, perda de conexão, sessão encerrada ou outra pergunta explícita não recebem essa exceção. A recuperação não reutiliza essa regra para repetir operações.

O monitor não pressiona Sim nem confirma perguntas por conta própria. Ele permite que o fluxo de observação já existente execute sua sequência: localizar a confirmação e o botão pelas referências aprovadas, clicar Sim, aguardar o fechamento, editar, preencher/conferir o texto, salvar, fechar e preparar outra pesquisa. A referência visual de confirmação corresponde ao título; não foi feita nova calibração nem presumida uma leitura nativa inexistente da pergunta.

## Testes

Passaram 10 testes específicos do reconhecimento e monitor, incluindo confirmação com texto nativo vazio, título repetido, pergunta legível, fases não relacionadas, mensagens de erro/sessão/conexão, pergunta de exclusão e recuperação. A regressão SAJ passou em 37 scripts.

No Windows emulado, outro processo apresentou uma janela de limpeza com a pergunta desenhada no cliente e sem texto nativo acessível. O monitor real ficou ativo durante toda a execução. O ensaio começou com a seleção já realizada, para verificar precisamente a etapa relatada pelo usuário.

Foram executados os cliques reais Limpar → Sim → Editar, a colagem real de um texto Unicode com acentos e quebra de linha, a leitura real do campo pelo motor aprovado, Salvar e Fechar. O teste verificou a persistência exata do texto e a ordem das operações antes de permitir a chamada da próxima pesquisa. Também confirmou a leitura de Confirmação com texto nativo vazio na etapa confirmar limpeza, sem registro de ocorrência inesperada. A seleção/consulta anterior é coberta pelos testes de regressão, incluindo o ensaio visual da 1.3.72.

Não houve operação no SAJ real. O ensaio usa dados fictícios, referências já distribuídas e um aplicativo de teste em Windows emulado. A adaptação à instalação real ainda precisa ser conferida pelo usuário.

## Preservação

O arquivo `consulta_saj.py`, os três motores SAJ aprovados de base e os motores de relacionamento/desdobramento permanecem idênticos em bytes à 1.3.72. Conserva os históricos, checkpoints, nomes das certidões, seleção com/sem SubFluxo e regras financeiras. Não altera nem publica dados de processos do usuário. Manual e diagnósticos locais ficam fora da publicação.
