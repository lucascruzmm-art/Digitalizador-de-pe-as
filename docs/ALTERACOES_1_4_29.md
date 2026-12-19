# Robô Sisbajud 1.4.29

A tabela da rotina SAJ passa a exibir uma coluna para cada ação selecionada: Juntada, Encerrar pendências, Sigilo: petições, Sigilo: decisão, Liberar peças e Alterar observação. Concluído aparece em verde e Não concluído em vermelho, por célula; as outras ações da linha conservam seus próprios resultados. Pendente e Em andamento identificam ações ainda não finalizadas. A coluna Detalhes preserva os motivos e as quantidades.

## Continuidade entre funções

Cada função tem até três tentativas, incluindo duas recuperações de navegação. A falha de uma função é registrada sem impedir as funções independentes. Por exemplo: juntada concluída, sigilo não concluído, liberação bloqueada e observação concluída. Encerradas as ações da linha, o robô pode continuar a próxima linha após restabelecer a navegação.

A liberação depende da retirada de sigilo: falha ou pendência em qualquer tipo selecionado (petições ou decisão) bloqueia a liberação. Antes de liberar, também se exige ausência confirmada de peças sigilosas; presença residual ou leitura inconclusiva bloqueiam o comando. Sem peças sigilosas, a liberação pode ocorrer normalmente, inclusive quando selecionada sozinha.

Gravações, assinaturas e importações parciais de resultado incerto não são repetidas automaticamente. Sua pendência é preservada enquanto o robô tenta restaurar a navegação para outra função. Confirmações de salvar/descartar não são respondidas automaticamente para forçar a continuidade. Se duas recuperações não restabelecerem uma tela segura, o lote pausa com os checkpoints preservados.

## Relatório e retomada

O XLSX inclui o resultado individual de cada função selecionada, as cores e os motivos em Detalhes por função, além do resumo temporal existente. A retomada preserva funções concluídas e tenta as pendentes. Apagar histórico ou alterar o número do processo limpa os resultados correspondentes. Os resultados calculados não são dados de entrada editáveis; os campos de entrada e Detalhes continuam com sua edição existente.

Verificação: combinações de sucesso/falha, dependência de liberação, ausência e incerteza de sigilo, checkpoints, duas linhas consecutivas, interface com rolagem horizontal, cores e XLSX. Testes nativos e instalador executados pelo GitHub Actions; validação no SAJ real permanece necessária.
