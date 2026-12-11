# Validação 1.3.58

Correção: segundo passo de Salvar/Confirmar depósito, mantendo agência 1897 já preenchida.

- 6 novos cenários: reabertura no primeiro Salvar; necessidade de segundo Salvar; agência divergente; Confirmar desabilitado; limite de repetição com retomada protegida; janela tem prioridade sobre Protocolar ao fundo.
- 26 regressões: preenchimento da agência e cancelamento de não-respostas, incluindo negativos, irrisórios, parciais, integrais, somente Resultado, excesso e retomada.
- Conferência de sintaxe de todos os módulos Python e preservação das funções anteriores de transferência.

Testes em Chromium com dados fictícios e respostas interceptadas, sem envio de ordens reais. Validação desta etapa pelo usuário no Sisbajud real pendente.
