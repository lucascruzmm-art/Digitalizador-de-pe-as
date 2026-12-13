# Validação da versão 1.3.71

Correção da verificação de foco da consulta e mudança da seleção sugerida pelo usuário. A versão 1.3.65 permanece como referência aprovada. A revisão atual aguarda teste no SAJ real.

## Seleção progressiva

Com linha e resultado único confirmados, o robô confere o estado inicial. Se a caixa já estiver marcada, segue sem enviar Espaço. Se estiver desmarcada, envia um Espaço e aguarda/confere a marcação. Envia o segundo somente se a caixa continuar reconhecida, na mesma posição e desmarcada. O fundo branco/azul deixa de determinar previamente a quantidade de teclas.

Se a marcação surgir entre o fim da espera e a reconferência, reconhece o sucesso e não envia outra tecla. Se a caixa sumir, mudar de linha ou ficar sem estado identificável, interrompe essa ação sem enviar o segundo Espaço. Após duas tentativas ainda desmarcadas, mantém o recurso anterior de um único clique central, seguido de conferência. Limpar/Editar continuam condicionados à marcação comprovada.

## Foco do SAJ

A 1.3.70 comparava o handle da janela guardada com o foreground diretamente. Esse teste podia rejeitar um contêiner interno do Fluxo/MDI, enquanto a janela principal do mesmo SAJ estava ativa. A leitura é normalizada para a raiz da janela; o restante do motor recebe a referência coerente da janela principal. Uma janela Fluxo de Trabalho independente só é aceita quando pertence ao mesmo PID e tem vínculo de proprietário/pai com o SAJ da consulta. Uma janela independente sem esse vínculo não é escolhida por ter título parecido.

O motor também passa a esperar brevemente durante a troca de foco após Alt+C. A espera antes de comandos tem limite de cinco segundos, sem ativar janelas nem enviar teclas a outro programa. As sondagens opcionais do rodapé retornam ausência temporária durante a transição, permitindo à consulta continuar sua espera limitada. Se o foco não voltar, registra o motivo, incluindo o título/PID ativo quando disponível, e segue a política de recuperação existente.

O supervisor reconhece Aguarde/Consultando/Pesquisando, sem botões e sem indicação de erro, somente na etapa de consulta. Espera o retorno da janela normal. Isso não autoriza confirmar diálogos de erro ou ignorar avisos em etapas de salvamento. Parar e emergência continuam prioritários.

## Validação

Passaram 24 testes específicos: foco entre frame e filho MDI, janela Fluxo vinculada, rejeição de janela não vinculada/outro PID/diálogo, espera com prazo, parada, aviso de processamento e seleção incremental. A matriz cobre branco/azul, marcação no primeiro ou segundo Espaço, caixa já marcada, resposta tardia, desaparecimento/mudança de linha, estado/contagem desconhecidos e recurso de mouse.

A regressão compreende 35 scripts SAJ. A consulta textual (17 testes) e a continuidade (30 testes) também foram verificadas. As três novas verificações de aviso Aguarde foram acrescentadas após a passagem dos 35 scripts e executadas na suíte específica completa.

No Windows emulado, outro processo criou um frame, um MDIClient real, um Fluxo filho, uma grade com foco de teclado e um checkbox Win32. O contexto começou guardando o handle do Fluxo filho, diferente do foreground principal. O teste enviou Espaços reais e leu a marcação do controle nativo. Confirmou um Espaço suficiente, dois quando necessário, contextos branco/azul informados ao seletor, caixa já marcada sem tecla e desaparecimento sem segunda tecla. Nenhum clique de recuperação foi necessário nesses casos.

O mesmo teste apresentou uma janela Aguarde temporária com o frame desabilitado. O supervisor reconheceu o aviso como processamento; a checagem esperou seu fechamento e o retorno ao Fluxo, sem enviar Espaços durante a espera. O teste de seleção usa a marcação do controle Win32 como fonte do estado; a detecção visual da caixinha mantém o código aprovado e seus testes próprios. Não houve operação no SAJ real.

## Preservação

Os motores aprovados de base, relacionamento e desdobramento foram comparados em bytes com a 1.3.70 e conservados. A alteração é aplicada ao observador da interface integrada e ao supervisor de continuidade. Mantém o nome das certidões da 1.3.70, os históricos, checkpoints, regras financeiras e demais funcionalidades. Não modifica nem envia documentos de processos reais. Manual e diagnósticos locais ficam fora da publicação.
