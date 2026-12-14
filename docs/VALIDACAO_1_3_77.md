# Versão 1.3.77

O log mostra o monitor interrompendo a própria janela Liberar os Documentos nos Autos Digitais, antes do Alt+L. O título exato passa a ser esperado nas três fases de liberação e durante a recuperação específica. Avisos com erro, conexão ou sessão não recebem essa exceção.

Mantém seleção, botão Liberar, Alt+L e espera existente. Se o mesmo formulário persistir após a espera, a ação não retorna sucesso. Na recuperação, envia WM_CLOSE apenas ao formulário ativo reconhecido do processo SAJ, conferindo o PID e aguardando seu fechamento antes da limpeza da tela. Não fecha os autos nem confirma outra operação. A falha continua registrada; uma recuperação impossível mantém a pausa técnica.

Passaram 10 testes específicos, 30 de continuidade e o ensaio existente de cabeçalho/seleção/liberação/Alt+L/limpeza. Cobrem fases permitidas, fases alheias, erros, sessão, conexão, monitor ativo, fechamento dirigido, troca de foco, outro formulário e persistência sem sucesso. Testes simulados; não houve execução no SAJ real.

Interface 1.3.76, históricos, observações e motores Sisbajud preservados. Referência aprovada 1.3.75 mantida.
