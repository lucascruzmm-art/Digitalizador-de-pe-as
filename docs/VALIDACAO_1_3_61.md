# Validação 1.3.61 — relacionamento

## Alteração

A importação antes abortava a planilha ao encontrar tipo numérico ou formato inválido. Agora conserva os valores e sinaliza a linha como NÃO APTO. O serviço revalida antes de gerar a entrada do motor e filtra essas linhas. O relatório Excel/CSV consolidado inclui as ocorrências; snapshots de um processo não sobrescrevem a marcação de uma linha inválida do mesmo processo. Históricos de retomada desconsideram linhas sem sucesso, inclusive processos inválidos registrados como NÃO APTO. A conferência dos documentos de históricos bem-sucedidos continua no motor.

A regra de múltiplos executados considera todas as linhas do processo, incluindo as inaptas, evitando contorná-la pela seleção ou filtragem. Não adiciona validação de dígitos verificadores nem completa zeros perdidos. O motor de consulta nativo permanece idêntico ao aprovado.

Editor compartilhado no integrado/avulso: Processo e Documento; dois cliques/F2, Enter/Tab e Esc. Bloqueado enquanto o robô opera. Corrigir uma linha reavalia sua aptidão. Alterações efetivas reiniciam resultados dos processos afetados e o plano/históricos da retomada da sessão; PDFs existentes e Excel original não são apagados/modificados. Uma edição sem mudança não reinicia o resultado.

## Verificações

- 8 testes anteriores de entrada, documentos, aliases, modelo, seleção e múltiplos, atualizando a expectativa de entrada numérica curta para NÃO APTO.
- 8 testes novos: importação mista, CSV inválido, edição e reavaliação, zeros/sinais/notação científica, precisão de processo numérico, lote totalmente inapto, linha inválida entre válidas e proteção contra contornar múltiplos executados.
- 8 regressões do fluxo Playwright: PDFs, Excel, retomada, documento truncado, avisos, interrupção e certidão divergente.
- Interface Windows emulada: carregar planilha mista, editar ambas as colunas, F2, Esc, revalidar, descartar retomada antiga após alteração, bloquear edição enquanto executa e preservar o Excel; editor também conferido no avulso.
- Regressão da interface integrada: seleção, worker simulado, erros, retomadas, exportação e isolamento dos modos SAJ.
- Sintaxe completa, integridade do ZIP e preservação dos demais motores.

Nenhuma consulta judicial real foi enviada nos testes. Validação pelo usuário em sessão real pendente.
