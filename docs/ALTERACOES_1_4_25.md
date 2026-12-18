# Robô Sisbajud 1.4.25

- Cadastro de petições pode ser localizado pela estrutura nativa e seus controles mesmo com exibição parcial.
- Rodapé fora da área útil não é tratado como desabilitado: usa Alt+S/Alt+F no formulário confirmado, preservando bloqueio de botões realmente desabilitados.
- Sigilo externo e protocolo ganham leitura por controles nativos; dados inconclusivos têm releitura da mesma seleção por até 3 segundos e são registrados como pendentes.
- Gravação por Alt+S continua exigindo recarregar a mesma petição, conferir protocolo e caixa desmarcada antes de contabilizar. Na árvore nativa, essa retomada dispensa coordenadas do título cortado.
- Após Fechar/Alt+F, confirma encerramento real do cadastro por até 5 segundos; F5 não é enviado com o cadastro aberto.
- Testes simulados, incluindo botões fora da área visível no Windows. Validar no SAJ real.
