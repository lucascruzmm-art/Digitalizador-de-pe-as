# Validação técnica 1.3.34

Integração da consulta de relacionamento no aplicativo principal, conforme prévia aprovada. A integração executável foi validada pelo usuário: “Totalmente funcional! A integração funcionou.” Código aprovado: `e8b8624bca8545d5e98b63609bb94c3dbf04a0b0`.

- 39 scripts locais de regressão SAJ/petições passaram.
- 17 testes unitários de relacionamento passaram: leitura de documentos, CSV/Excel, históricos, PDFs, consultas no Chromium com DOM simulado e conexão CDP local sem encerrar o navegador.
- 5 scripts gráficos passaram no Windows emulado: relacionamento integrado, menu por rotinas, métricas, retomada/edição e exportação.
- O novo teste gráfico exercita a tela real, worker fora da thread Tk, isolamento das duas listas, restauração da seleção/planilha SAJ, execução simulada com sucesso/erro/pendente, retomada somente de erros, retomada dos pendentes, timer congelado na pausa, exportação em três colunas, preservação da entrada e exclusão múltipla.
- AST das funções e classes preexistentes do arquivo principal permanece equivalente à 1.3.33, normalizando apenas os rótulos de versão; a composição final acrescenta uma subclasse de interface. Motores SAJ, imagens, calibrações e BATs preservados byte a byte.
- Motor de relacionamento idêntico ao avulso validado; apenas imports de planilhas/serviço passaram a aceitar uso como pacote e avulso.

Não foram realizadas consultas em processo real nem utilizados login ou credenciais de tribunal no ambiente de testes. A aparência foi conferida em captura da interface real com dados ilustrativos. A 1.3.34 passa a ser a última versão integrada aprovada e referência estável funcional.
