# Versão 1.3.93

Todos os relatórios/exportações do integrado usam XLSX. O diálogo SAJ oferece somente Excel e o exportador não escreve CSV. Se uma extensão diferente for digitada manualmente, corrige para .xlsx; gera um arquivo Excel real, preservando as abas Resultados e Resumo da execução.

Relacionamento, Desdobramento e Desdobrar Ordens já exportavam XLSX. Suas interfaces e exportadores, inclusive os avulsos e modelos, agora normalizam a extensão antes de gravar. Nas interfaces com proteção da entrada, a normalização ocorre antes da comparação para não sobrescrever entrada.xlsx ao receber o nome entrada.csv.

A mudança abrange relatórios e opções de exportação. Leitura de CSV antigos como entrada/histórico e registros internos de controle permanecem compatíveis; nenhum arquivo anterior é apagado ou convertido automaticamente.

## Verificação

- 54 scripts de regressão passaram.
- Relatórios reais reabertos com openpyxl nas rotinas SAJ, Relacionamento, Desdobramento e Desdobrar Ordens.
- Modelos gerados com extensão manual CSV resultam em XLSX válido, sem arquivo CSV.
- Diálogos de salvar distribuídos oferecem somente XLSX.
- Teste da interface SAJ protege entrada.xlsx depois de normalizar entrada.csv.
- Resumo temporal da 1.3.92 preservado; teste passou a verificar XLSX em vez da antiga exportação CSV.
- Teste do relacionamento confirma seus cinco relatórios automáticos XLSX e retomada por históricos XLSX/CSV anteriores.

Históricos preservados. Referência aprovada 1.3.91; revisão 1.3.93 aguarda validação do usuário.
