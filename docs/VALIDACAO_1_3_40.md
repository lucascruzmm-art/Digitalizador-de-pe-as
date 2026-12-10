# Validação local — integrado 1.3.40

Primeira implementação de Desbloqueio com revisão humana obrigatória por ordem. A única regra de valor é o total do cabeçalho maior que zero e menor que 150 reais. Os painéis verdes identificam quais instituições receberão Desbloquear valor; não se somam nem classificam seus valores individuais e não se alteram os valores automáticos. A rotina de desbloqueio lê somente o cabeçalho, sem analisar a coluna Valor/dívida das tabelas; mais de um total exige conferência manual nesta primeira versão.

## Verificação executada

- 15 cenários de motor: `PYTHONPATH=tests python -m unittest test_desbloqueio -v` em desdobramento_sem_transferencia/. A bateria inicial de 13 passou, seguida de testes focados da versão final, incluindo o novo cenário de painel Material identificado pelo aria-controls do conteúdo. Os testes finais repetiram também o fluxo normal, a retomada após recibo rejeitado e a resposta incerta de protocolo.
- Cenários: total do cabeçalho com valores individuais deliberadamente ilegíveis/divergentes, todas as instituições verdes e rolagem, painéis recolhidos, zero e 150 excluídos, 149,99 elegível, revisão pular/parar/ausente, dados alterados, rascunho anterior, extração do juiz sem assessor, senha ausente, duas ordens com recibos separados, Resultado combinado em subpasta, trava de perfil, recibo rejeitado recuperado sem novo protocolo, resposta incerta impedindo nova confirmação e painéis Material sem id no elemento raiz.
- Dois testes de serviço/CDP: `python -m unittest discover -s tests -p 'test_*pacote_cdp.py' -v`. Serviço de Desbloqueio revisado com recibo e serviço de Resultado existente. Todas as requisições foram interceptadas; navegador e aba de relacionamento permaneceram abertos.
- Quatro scripts gráficos no Windows emulado: test_desbloqueio_interface_windows.py, test_subopcoes_desdobramento_windows.py, test_desdobramento_integrado_windows.py e test_relacionamento_integrado_windows.py. O diálogo de revisão foi repetido após ajustar sua tabela/rolagem. A revisão mostra o plano e exige uma escolha; não envia automaticamente nem oferece aprovação global. Dados fictícios e serviço substituto.
- Um teste adicional com Python do Windows confirmou a trava exclusiva nativa, a leitura do diário após reinício e o bloqueio de um plano cuja assinatura/identidade foi alterada.
- Compilação de todos os fontes e preservação byte a byte dos motores SAJ, relacionamento e consulta de Resultado. Somente a composição da interface e o despacho do serviço receberam a nova rotina; o módulo financeiro está separado.

## Comportamento de retomada

O diário registra marcos antes de Salvar e Confirmar. Confirmação incerta, rascunho salvo sem protocolo confirmado ou intervenção em uma preparação interrompida exigem conferência manual; não existe retentativa automática de envio financeiro. Ordem protocolada confirmada pode retomar somente a obtenção do recibo. Senha preenchida é checada como booleano; o valor da senha não é lido para Python ou logs.

A aprovação de uma ordem corresponde ao processo, protocolo, juiz, total e instituições apresentados. Os dados são revalidados após a revisão. Perguntas de autenticação não preenchidas não são confirmadas. O novo fluxo não foi executado no Sisbajud real. O layout real dos controles e o formato do recibo ainda precisam ser conferidos pelo usuário; o PDF que não passar na validação fica preservado, sem repetir protocolo. Nenhum dado de processo, executado ou juiz das capturas foi incluído nas fixtures publicadas.
