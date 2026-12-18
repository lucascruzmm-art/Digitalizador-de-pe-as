# Robô Sisbajud 1.4.22

- Corrigida a âncora do rótulo Processo: sua largura nativa não pode deslocar o clique para o foro ou outro campo.
- Na Visualização de Autos, procura a primeira caixa de edição abaixo do rótulo para conferir a limpeza e preencher o próximo processo. Mantida alternativa visual quando não há controle nativo.
- Se o clique em Limpar não confirmar o campo vazio em dois segundos, tenta Alt+L uma vez, confere novamente e só então permite o próximo preenchimento.
- Quando Limpar não é localizado pelo Windows, usa diretamente o Alt+L já autorizado no contexto dos autos, sem OCR demorado do rodapé.
- Preservados os resultados das ações concluídas, a abertura sem leitura numérica após F12, a juntada e a regra de seleção para observação.
- Testes simulados no Windows; validar no SAJ real.

- Incluído RELATORIO_ESPERAS_SAJ_1.4.22.xlsx com resumo e inventário estático das esperas de todas as funções SAJ.
