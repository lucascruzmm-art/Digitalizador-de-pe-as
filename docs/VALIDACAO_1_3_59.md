# Validação 1.3.59

## Comportamento aprovado

Três funções independentes: Resultado, Desbloqueio e Transferência. Não há quarta caixa Negativos. Resultado autoriza negativos (cancelamento das não-respostas e recibo, ou PDF do resultado quando não há não-respostas). Desbloqueio autoriza irrisórios e Transferência autoriza parciais/integrais sem excesso. As não-respostas acompanham a ação da categoria. Sem a função financeira correspondente, Resultado permite apenas salvar o resultado. Excesso não tem ação nem PDF, com texto Valor excedente | Pendente de desbloqueio. Retomadas obedecem ao escopo atual e preservam o histórico. Históricos antigos de irrisórios sem a classificação gravada continuam reconhecidos pelo total, sem mudar sua assinatura ou reenviar protocolos.

Nova caixa Sem restrição de período: mantém as datas na preferência, desabilita os campos quando marcada e envia filtro vazio. Confere ausência de filtros anteriores e aceita ordens de qualquer data somente neste modo. Consultas com datas continuam com validação e calendário existentes.

## Verificações

94 testes automatizados com dados fictícios:

- 5 testes de regras: matriz das oito combinações/cinco classificações, nenhuma função impede iniciar, excesso prevalece sobre textos antigos, período opcional e datas inválidas.
- 14 negativos: sete seleções de funções, com e sem não-respostas.
- 7 irrisórios, 14 parciais/integrais e 7 excessos: todas as sete seleções ativas, verificando ações de página, quantidade de PDFs, protocolo, texto e ausência de aprovação final automática.
- 2 retomadas após mudar as funções e 3 consultas sem período, incluindo limpeza de datas antigas e rejeição de filtro residual não editável.
- 11 testes de controles bancários, cadastro, cores e textos.
- 24 regressões: segunda confirmação do depósito, calendário e continuidade/retomada do lote após erros.
- 7 testes anteriores atualizados para as novas regras de negativos, excesso e cancelamentos.

Interface Windows emulada verificada separadamente: marcação da nova caixa, desabilitação das datas, preservação das datas ao desmarcar, bloqueio dos controles durante execução, parâmetros do worker e preferências, em duas resoluções. Script: tests/test_interface_periodo.py, executado com ROBO_TEST_RUNTIME (runtime Windows) e ROBO_TEST_DEPS opcional (dependências de teste).

Todos os módulos Python compilados. Verificados os arquivos preservados e integridade do ZIP. Transferência (incluindo a segunda confirmação com 1897) permanece idêntica à 1.3.58. Histórico não é apagado pela atualização.

Os testes usam Chromium com rotas interceptadas e não enviam ordens reais. Validação desta versão no Sisbajud real ainda pendente.
