# Validação da versão 1.3.67 — otimização do relacionamento

A rotina integrada e a avulsa passam a registrar cada resultado em REGISTRO_RELACIONAMENTO.jsonl com flush/fsync. Excel e CSV consolidado são checkpoints a cada 20 resultados ou 60 segundos, por temporizador independente da consulta, e ao finalizar/parar. Inicial e final também emitem a lista completa para manter compatibilidade; durante a execução, cada evento leva somente as linhas alteradas. Índices mantêm contagens e progresso sem percorrer a lista a cada resultado. Os indicadores visuais atualizam os itens selecionados/visíveis.

## Continuidade e recuperação

Excel ocupado ou erro de geração de relatório deixam uma pendência informada, sem impedir novas consultas enquanto o registro individual puder ser confirmado. O temporizador e o fechamento tentam atualizar os arquivos novamente. A falha do registro individual interrompe o lote sem contabilizar o resultado como confirmado. Não se altera a classificação jurídica nem as regras de consulta.

Ao conferir/carregar a mesma planilha na mesma pasta de resultados, a última execução pendente correspondente é recuperada. Retomar lote e Retomar erros usam o registro individual; quando recebem um CSV de execução nova, preferem o registro individual ao lado dele, para aproveitar resultados posteriores ao checkpoint. Históricos CSV antigos continuam funcionando. Somente sucessos validados são reutilizados no motor; erros podem ser consultados novamente. Iniciar lote no integrado segue sem importar históricos. A última linha incompleta do registro é desconsiderada; uma sequência interna inconsistente é rejeitada. A entrada permanece intacta.

Os controles são arquivos locais por execução. A recuperação automática exige o mesmo conjunto de linhas, processos e documentos. Excluir ou alterar esses controles retira a possibilidade de recuperar o progresso correspondente. Não há mudanças nos históricos do desdobramento ou nas preferências do Windows.

## Verificação

Passaram 83 testes automatizados distintos do relacionamento: os 66 existentes e 17 de persistência/índices. A execução de regressão teve 79 testes; os 17 de persistência finais incluem 4 verificações acrescentadas depois e os demais repetidos após os últimos ajustes.

As verificações novas incluem: checkpoints e eventos incrementais; temporizador durante espera sem nova consulta; resultados recebidos durante gravação concorrente; Excel ocupado, desocupação e erro de serialização; parada/retomada; erros consultados novamente; histórico CSV antigo; última linha incompleta; controle alheio corrompido; entrada diferente; nova rodada sem histórico; falha de registro; e queda real de processo filho com 27 resultados no registro e 20 no Excel, recuperando os 7 restantes antes de consultar os próximos.

No motor/serviço da 1.3.67 foram processados 5.000 resultados com consultas substituídas: 3.500 COM RELACIONAMENTO, 1.000 SEM RELACIONAMENTO, 250 CPF/CNPJ INVÁLIDO e 250 CPF/CNPJ INEXISTENTE. Foram gerados e validados 1.000 PDFs fictícios pelo caminho normal do motor. As 252 gravações completas do Excel, o registro individual e a recuperação foram comparados aos resultados esperados, sem perdas/duplicações. A entrada não foi alterada. Esse teste não representa consultas reais nem tempo de operação do Sisbajud.

A interface Windows emulada confirmou 5.000 alterações com somente 5.000 escritas de linhas no integrado, seleção de 5.000, métricas, contadores, Retomar erros, nova rodada e recuperação ao conferir/carregar. O avulso também recebeu 5.000 alterações preservando seleção e contadores. Edição de Processo/Documento, atalhos e preservação do Excel foram conferidos. A exibição adaptável foi conferida em quatro tamanhos de janela.

Nenhum ato foi executado em Sisbajud/SAJ real. A 1.3.65 permanece como referência aprovada; a 1.3.67 aguarda validação do usuário. As propostas gerais da auditoria e Todas as pendências não fazem parte desta revisão.
