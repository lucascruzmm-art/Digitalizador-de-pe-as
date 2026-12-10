# Validação local — integrado 1.3.38

A única alteração funcional é a pausa entre tentativas do relacionamento: passa a 5 segundos fixos em todos os avisos, sem aumento progressivo. O laço sem limite de tentativas, a repetição do mesmo documento, a reconstrução da pesquisa, a certidão validada e o cancelamento cooperativo foram preservados.

## Verificação

- Dez testes: `PYTHONPATH=tests python -m unittest test_retentativas test_fluxo_playwright.Fluxo.test_limite_pode_ser_interrompido_sem_marcar_negativo -v`, dentro de relacionamento_bancario/.
- Conferência das pausas: avisos repetidos esperam 5/5/5; mensagens de tipos distintos esperam 5/5/5/5; avisos com outro tempo no texto também usam 5; recuperação temporária usa 5/5/5.
- Preservados os testes de resultado positivo, certidão negativa, ordem dos processos, cancelamento durante pausa, excesso persistente, pergunta sem botão seguro, resposta não numérica e saída da rotina.
- As pausas entre tentativas são encurtadas apenas no teste, com conferência do valor de 5 segundos solicitado ao mecanismo real de espera. A interrupção cooperativa é exercitada numa pausa longa real.
- AST confirma que somente consultar() mudou no motor. Os demais métodos, UI de consulta e motores SAJ/desdobramento foram preservados; no principal e no avulso só mudaram os textos de versão.

A 1.3.37 foi validada pelo usuário. Esta revisão do intervalo aguarda teste na sessão real do Sisbajud.
