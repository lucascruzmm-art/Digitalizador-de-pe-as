# Validação da versão 1.3.68 — controles de execução e avisos

## Comportamento

O integrado recebe um controle comum às rotinas SAJ, relacionamento e desdobramento. Pausar solicita concluir e registrar o processo atual; o sinal de parada é acionado antes de iniciar o próximo. A interface mostra Pausando e, após o encerramento do worker, Pausado com o próximo processo. Continuar usa somente os processos restantes dessa execução, preservando tempo e resultados; erros anteriores ficam para Repetir erros. Iniciar lote e Executar seleção ficam desabilitados durante a pausa. Parar permite encerrar a pausa ou solicitar a interrupção da execução.

Um monitor independente lê GetCursorPos no Windows a cada 50 ms durante a execução. O canto superior esquerdo da tela principal (0 a 2 px em cada eixo) aciona o mesmo sinal cooperativo de parada. Não requer foco no robô. O fail-safe do PyAutoGUI continua ativo. A interrupção é atendida nos pontos de verificação dos motores, inclusive na importação do histórico do relacionamento; não se encerra à força a thread nem o navegador.

Após emergência, o robô aguarda o motor registrar/encerrar e abre uma janela sobreposta. Iniciar lote do começo abre uma nova execução de toda a lista carregada. Continuar abre as escolhas Repetir último processo e Seguir para o próximo. Se nenhum processo chegou a começar, oferece continuar no primeiro. A repetição escolhida fica restrita àquela linha: no SAJ, as etapas/checkpoints dessa linha são desconsiderados na preparação; no relacionamento, o sucesso anterior desse documento é excluído da importação para permitir uma nova consulta. O histórico em disco e os demais processos permanecem. No desdobramento, o histórico de ordens e a disponibilidade dos comandos continuam sendo verificados pelo motor existente.

Escolher o próximo não marca o processo interrompido como concluído. Se a lista de continuação estiver vazia, o robô informa que não há próximo processo. Conferir uma nova lista reinicia o contexto dos controles sem apagar os históricos da rotina. Mudanças nos processos/documentos ou opções impedem continuar um lote incompatível; Parar libera um novo início.

Lote concluído aparece apenas quando o motor informa que percorreu a lista da execução, inclusive com ocorrências contornáveis. Não aparece como conclusão após pausa, emergência, parada manual ou falha global. A janela usa topmost do Tk e SetWindowPos/SetForegroundWindow no Windows, é centralizada na tela principal e permanece até OK. A mensagem pede conferir resultados e ocorrências; não declara que todos os processos tiveram sucesso.

## Verificações

Passaram 121 testes automatizados distintos, contados entre as seguintes execuções: 89 do relacionamento (87 na regressão e 6 testes finais de controle, dos quais 2 foram acrescentados depois; os 17 de persistência e os 8 de fluxo foram repetidos após os ajustes), 13 do controle/preparação/motor SAJ, 4 de pausa no desdobramento e 15 de regressão de lote contínuo do desdobramento.

Os testes novos conferem pausa antes do primeiro e entre processos, conclusão do último mesmo com pausa solicitada, emergência, repetição/avanço, preservação de repetição explícita durante nova pausa, seleção múltipla SAJ, repetição sem apagar checkpoints de outras linhas, registro antes de pausar, interrupção durante a leitura de histórico e preservação dos resultados já conhecidos. A repetição solicitada e interrompida antes da consulta fica pendente no registro, evitando reaproveitar um sucesso antigo como se a nova consulta tivesse ocorrido. No desdobramento, pausa entre processos preserva SEM ORDENS e AGUARDANDO do anterior.

Na interface Windows emulada, com motores substituídos, passaram os três modos: SAJ, relacionamento e desdobramento. Foram acionados os botões de pausa/continuação, reinício do começo, repetição e avanço após emergência; foram verificados bloqueio de início durante pausa, recusa de dados alterados e recarga de lista. A detecção do canto também foi exercitada com SetCursorPos/GetCursorPos no desktop isolado de teste. Um segundo processo abriu outra janela antes de o aviso ser exibido; WindowFromPoint confirmou que o centro do aviso de conclusão estava visível sobre ela. Foi feita inspeção da captura do aviso centralizado.

A interface com 5.000 alterações incrementais e a exibição adaptável em quatro tamanhos de janela foram verificadas novamente. A validação usa dados fictícios, páginas interceptadas, arquivos temporários e Windows emulado. Nenhum ato foi executado em SAJ/Sisbajud real. O suporte de pausa e avisos desta revisão é da interface integrada; as interfaces avulsas mantêm seus controles próprios.

## Preservação

A gravação por processo e checkpoints de 20 resultados/60 segundos do relacionamento continuam ativos. Na retomada, resultados conhecidos são conservados no registro antes da releitura do histórico, para que uma emergência nessa etapa não perca avanços anteriores. A linha explicitamente escolhida para repetição fica pendente, com seu sucesso antigo excluído dessa recuperação. Regras financeiras, juízes, classificações, códigos de juntada e demais rotinas não foram alterados; foram acrescentados pontos de verificação antes de iniciar processos.

A 1.3.65 permanece registrada como referência aprovada. A 1.3.68 aguarda validação em uso pelo usuário. Esta versão não implementa Todas as pendências nem as demais propostas da auditoria geral de continuidade.
