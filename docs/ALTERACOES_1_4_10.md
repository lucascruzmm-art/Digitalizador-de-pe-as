# Robô Sisbajud — 1.4.10

Exibe os resultados concluídos como MINUTADO DD/MM (por exemplo, MINUTADO 17/12), tanto na interface quanto no XLSX. Usa a data registrada de confirmação do protocolo, preservando-a ao retomar ou gerar novamente o recibo. Resultados antigos usam a data de conclusão disponível no histórico; sem data conhecida, não inventa uma data.

Mantém o estado interno MINUTADO para preservar contagens, histórico e proteção contra duplicação. Avisos adicionais, como recuperação judicial, continuam após o resultado. Nenhuma alteração no ícone ou nas outras rotinas.

Testes: formatação com dia/mês, prioridade da data do protocolo, recuperação judicial, histórico sem data, persistência e retomada; regressões do Minutar e instalação Windows. Sem operações judiciais reais.
