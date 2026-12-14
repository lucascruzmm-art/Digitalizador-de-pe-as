# Versão 1.3.78

O log recebido contém spForm vazio durante a abertura da liberação, Aplicação não conectada, campo Processo não visível e falhas de foco/reconhecimento dos autos. Não comprova uma causa única para todos os casos.

A ação Liberar peças, incluindo sua preparação, admite três tentativas. Após uma falha recupera o contexto e reconsulta o mesmo processo; somente após esgotar as tentativas registra a pendência definitiva dessa ação. Falhas intermediárias continuam no Histórico/diagnóstico. Outras ações não são repetidas; libera somente as peças ainda aguardando liberação na página consultada. Uma liberação já concluída não é repetida por falha posterior na limpeza.

spForm vazio, sem botões, é tolerado apenas na etapa clicar no botão de liberação, com espera limitada de cinco segundos antes de Alt+L. Não envia Alt+L a esse formulário persistente. Aplicação não conectada usa o tratamento de conexão existente, limitado a três minutos. Parada manual/emergência e impossibilidade de recuperar a tela continuam prevalecendo.

Passaram cenários de zero, uma, duas e três falhas, repetição com nova preparação do mesmo processo, parada manual, escopo do spForm e classificação da conexão; mais 10 testes da janela de liberação e 30 de continuidade. Testes simulados, sem execução no SAJ real. Históricos, interface e referência aprovada 1.3.75 preservados.
