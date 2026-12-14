# Versão 1.3.92

## Relatórios das funções SAJ

Juntada, Petições, Decisão, Liberação, Observação e Transição de Fila usam o exportador comum. Resultados XLSX mantém as colunas e recebe a aba Resumo da execução. CSV mantém o cabeçalho na primeira linha e acrescenta campos de resumo, repetidos por linha para permitir filtro e reimportação.

O resumo contém início, término, referência da exportação, situação, tempo total, média total, tempo líquido, média líquida, quantidade finalizada, sucessos, erros, funções e critérios de cálculo. Datas e durações são valores nativos no Excel, com duração [h]:mm:ss. CSV exibe data/hora e HH:MM:SS, sem reiniciar a duração em 24 horas.

Total é o intervalo desde o início original até concluir o lote; inclui o intervalo parado antes de Continuar. Em relatório parcial, usa o instante da exportação e deixa o término em aberto. Ao concluir, congela o término. Líquido soma só os intervalos ativos; pausa, emergência, parada manual e pausa técnica ficam fora. Esperas normais do SAJ e recuperação automática dentro da execução contam como atividade.

As duas médias dividem pelos resultados finais vigentes de linhas desta execução: sucesso ou erro, incluindo ausência de peças. Linha interrompida não entra no divisor. Eventos duplicados não duplicam a contagem; correção de sucesso para erro continua sendo uma linha. Continuar acumula e preserva o início original. Iniciar lote reinicia as métricas. Nenhuma linha finalizada resulta em média indisponível, sem divisão por zero.

O callback do worker enfileira eventos com instante monotônico. O Tk consome a fila e o exportador usa um único resumo consistente. Horários locais são ancorados no início e avançam pelo relógio monotônico; alterações no relógio do computador durante a execução não distorcem os intervalos. O rodapé informa tempo líquido e média líquida pelo mesmo divisor dos relatórios.

## Verificação

- 53 scripts passaram.
- Pausa seguida de Continuação: total inclui o intervalo parado e líquido soma os trechos ativos.
- Pausa técnica, emergência, exportação parcial, finalização, reinício e execução sem resultado.
- Erro no divisor das médias; interrupção excluída; eventos duplicados e retificação do histórico.
- XLSX gerados e reabertos para cada função SAJ: datas/durações nativas, contagens e nomes das funções.
- CSV gerado e reaberto: campos adicionais e colunas anteriores preservados.
- Duração de 100 horas e proteção contra fórmulas nos dados de entrada.
- Exportador real da interface com destino temporário e leitura do arquivo final.
- Interface Tk no Windows em ambiente emulado: callback em thread, contagem, tempo congelado, reinício e rodapé sem sobreposição nas larguras 1366 e 1024.

Históricos preservados. Código das rotinas SAJ aprovado na 1.3.91 mantido; alteração limitada a métricas, exportação e identificação da versão. A 1.3.91 foi registrada como referência aprovada. Revisão 1.3.92 aguarda validação do usuário.
