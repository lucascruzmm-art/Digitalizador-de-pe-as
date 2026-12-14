# Versão 1.3.85

O log mostra as ações Petição, Decisão e Liberar peças falhando na confirmação dos autos após F12, antes de qualquer ação nos documentos. As novas tentativas repetem a mesma abertura sem sucesso.

A abertura passa a selecionar e conferir a linha única da consulta antes de F12, usando a seleção já existente de Espaço com conferência. O teste de ordem exige seleção antes da tecla F12. Mantém a espera mínima após abertura e a conferência completa dos autos nas ações documentais.

O ensaio Win32 com controles em outro processo reproduziu GetWindowText retornando vazio para o campo Edit, apesar do conteúdo estar disponível por leitura direta do controle. A rotina usa a leitura do controle nesses casos. Conserva a busca anterior 13+7 e acrescenta reconhecimento de um/três/quatro segmentos vizinhos do CNJ, exigindo os 20 dígitos, título de Visualização de Autos, contêiner comum e campos visíveis sem obstrução. Não libera ações apenas por ter pressionado F12.

Passaram 46 scripts de regressão, incluindo espera mínima após F12, transição isolada, ausência de pendência, fluxo combinado de sigilo/liberação, juntada/reconferência, observações e continuidade. O teste Windows emulado usa outro processo com controles reais: CNJ inteiro e em três/quatro campos reconhecidos, número divergente rejeitado. Testes simulados também rejeitam outro programa, campo encoberto e outra tela. Não houve operação no SAJ real; validação do usuário pendente.

Relatórios XLSX e botão Modelo removido na 1.3.84 preservados, assim como históricos e motores Sisbajud. Referência aprovada 1.3.83 mantida.
