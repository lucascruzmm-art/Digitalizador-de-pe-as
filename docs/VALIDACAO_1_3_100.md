# Versão 1.3.100

## Pausa pelo mouse em todas as funções do integrado — 1.3.100

Arrastar o mouse ao canto superior esquerdo da tela passa a solicitar pausa imediata em todas as funções disponíveis do integrado. O botão Continuar retoma a partir do processo interrompido. Mantém as etapas já confirmadas, os registros e as proteções existentes para ações cujo salvamento/protocolo ainda não pôde ser confirmado.

Aplica-se a Encerrar pendências/Transição, Juntar documento, Retirar sigilo de petições e decisões, Liberar peças, Alterar observação, Relacionamento e todas as combinações de Resultado, Transferência e Desbloqueio. A mudança é no acionamento pelo mouse; o botão Pausar das demais rotinas mantém seu comportamento aprovado. Parar continua sendo uma ação distinta.

O sinal de pausa é imediato e observado pelas verificações dos motores. Um comando já enviado ao aplicativo/site pode terminar antes de devolver o controle; a pausa não desfaz ações já despachadas. Ao retomar, continuam valendo as conferências do histórico, especialmente para juntada e protocolo incertos.

Corrige a janela de tempo no início SAJ que poderia apagar uma pausa recém-recebida. No desdobramento, pausa aparece como PAUSADO e entra no contador de pendentes, preservando a linha anterior e os registros da ordem. Se a última linha já foi confirmada e o lote concluiu, não cria uma pendência artificial.

Passaram 60 scripts de regressão, o teste da interface em seis funções SAJ, sete combinações de desdobramento e relacionamento, além do teste dos motores de desdobramento com pausa durante a segunda consulta e retomada só dessa linha. Os testes usam sistemas simulados; validação no cartório pendente. Históricos, três XLSX do relacionamento, Proporção e limite de vinte tentativas preservados.

## Verificações específicas

O monitor compartilhado do mouse chama a pausa imediata independentemente do modo ativo. Antes, somente o relacionamento convertia a emergência em pausa; SAJ e desdobramento encerravam como interrupção. O sinal retém a linha atual e as seguintes e não inicia o próximo processo.

O teste Tk real percorre quatorze casos: seis funções SAJ, as sete combinações não vazias dos três campos de desdobramento e relacionamento. Confere o sinal imediato, estado PAUSADO, botão Continuar, início de outro lote desabilitado durante a pausa e retomada a partir da linha atual, sem repetição explícita das concluídas.

O teste dos motores usa duas linhas. A primeira conclui sem ordens; na segunda, solicita emergência dentro da consulta. Confere PAUSADO, preservação da primeira linha e retomada somente da segunda. Abrange as sete combinações do motor integrado e o motor de resultado. Não realiza protocolos reais.

O teste do arranque SAJ injeta uma pausa entre ativar a execução e iniciar a thread. Confirma que o sinal permanece ligado para o trabalhador. As bases aprovadas de SAJ, observação, transição e petições foram preservadas byte a byte. Sessenta scripts anteriores/novos passaram, incluindo os quatorze testes unitários de controle e os seis de controle do relacionamento. A função de pausa por botão nas outras rotinas continua sendo verificada pelos testes existentes.

Não modifica o protótipo avulso Minutar, que permanece fora da integração. Mantém a referência estável 1.3.96 e não limpa históricos.
