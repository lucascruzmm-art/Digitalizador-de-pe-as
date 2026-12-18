# Robô Sisbajud — 1.4.16

Todas as funções da rotina SAJ passam a usar Alt+S para Salvar e Alt+F para Fechar quando o botão não é localizado ou não está acessível para clique, restritos ao formulário confirmado do mesmo SAJ.

- Salvar da Digitalização/juntada, Salvar/Fechar de petições e de observação, fechamento da Digitalização e de Pendências e Prazos, incluindo recuperação de editores e diálogos.
- A alternativa também funciona se o clique for explicitamente informado como não enviado. Pausa, mouse de emergência, janela diferente e botão nativo desabilitado não são contornados.
- Falha durante uma chamada de clique com resultado desconhecido ou na espera posterior não provoca reenvio de Salvar. O comando é preservado como incerto e a continuidade trata a pendência sem repetir a gravação.
- Petições mantêm conferência de processo/protocolo e Sigilo externo; Alt+S continua exigindo recarga e conferência da mesma petição. Na Digitalização, Alt+S precisa confirmar a desabilitação do Salvar antes de contabilizar a juntada.
- Mantém atalhos anteriores de consulta, limpeza, confirmação de pendências e assinatura/liberação. Não altera as rotinas web do Sisbajud.

Validação: 15 casos de alternativa/bloqueio; regressões de observação, petições e continuidade; Alt+S e Alt+F reais em formulários simulados no Windows e testes do instalador. Nenhuma operação judicial real executada.
