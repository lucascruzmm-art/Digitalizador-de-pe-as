# Validação local — integrado 1.3.46

## Evidência e alteração

O histórico fornecido confirma 1.3.45 e retorno à consulta após o detalhe, sem mensagem de juiz ou erro OCR. O código permitia marcar como concluída uma ordem cujo plano não continha contas detectadas; também havia passagem sem explicação para total fora da faixa. O log antigo não distingue esses casos e não comprova a causa no DOM real.

Foi reproduzida uma limitação do detector: alfa abaixo ou igual a 0,2 era descartado; fundo de tbody/table/wrapper era ignorado. Os dois detectores (abertura de painéis e coleta de contas) passam a compor cores CSS de baixo para cima sobre branco, por célula, até o painel bancário. Cinza opaco sobre verde não deve produzir conta verde. Apenas a última resposta continua sendo considerada, sem soma/leitura dos saldos individuais.

criar_plano() informa total/classificação e contas; interrompe antes do OCR se o total for irrisório e nenhuma conta puder ser localizada. O serviço explicita as demais passagens sem nova ordem, preserva interrupção em erro e gera diagnóstico de leitura para ConferenciaNecessaria. Não altera o OCR, seis nomes, escolha Ação, autenticação, diário ou recibo.

## Testes

- `python -m unittest test_cores_respostas.CoresRespostas test_ocr_juiz -v`: 16 testes aprovados antes da inclusão do último cenário de fluxo.
- `python -m unittest test_cores_respostas.CoresRespostas.test_fluxo_sem_conta_detectada_para_na_ordem_e_grava_diagnostico -v`: mais um teste aprovado.

Use PYTHONPATH=tests:/workspace/work/desdobramento_test_deps na pasta desdobramento_sem_transferencia.

17 cenários aprovados: 11 de OCR/fluxo com reconhecimento simulado; verde com alfa 0,05/0,1/0,2; fundo em células/tbody/table/wrapper; cinza opaco; total irrisório sem contas interrompe antes do juiz; limites zero e 150; fluxo completo sem conta reconhecida permanece na ordem, não salva/protocola e produz diagnóstico.

Ambiente Linux, Chromium real com dados fictícios. OCR Windows simulado, sem emissão de ordem real. A verificação no Sisbajud real permanece pendente.
