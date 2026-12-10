# Validação local — integrado 1.3.43

## Alterações

- juiz_texto_cabecalho(): leitura do nome no texto renderizado entre o título dos dados da ordem e o campo obrigatório/total das contas; recorta os demais rótulos dos metadados. Complementa a busca DOM existente, preservando rejeição de nomes divergentes, assessor, números e campos misturados.
- abrir_respostas(): abre contêineres de executados e painéis com última resposta verde identificada no conteúdo DOM. Não clica em contas com resposta cinza; painéis sem conteúdo conhecido exigem conferência manual. A cor de conteúdo recolhido é lida sem interagir com esse painel. Não classifica pelos saldos individuais.
- selecionar_desbloqueios(): aguarda opção de autocomplete com o nome exato e clica; Enter é alternativa quando não há opção acessível. Confere o texto final do campo. Nenhuma mudança em Salvar, Protocolar, senha, diário ou validação do recibo.

## Verificação

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_desbloqueio test_juiz_cabecalho -v`, em desdobramento_sem_transferencia/.

Casos novos: metadados em tabela com tags font; nome renderizado em linhas de article; sugestão de juiz que aparece após digitar; conta cinza recolhida permanece sem clique enquanto uma verde recolhida é aberta. Mantém fluxos completos de múltiplas contas verdes, recibos separados, confirmação por Enter, cancelamento e retomada sem reenviar protocolo.

Páginas fictícias com rede interceptada. O HTML real do usuário não foi inspecionado; a correção trata estruturas adicionais que reproduzem a fragilidade do leitor anterior, sem atribuir a elas a causa comprovada no Sisbajud. Nenhum desbloqueio real realizado. Dados reais, imagens e vídeo não foram publicados.

Resultado: 31 testes aprovados (17 de desbloqueio e 14 de leitura do juiz). Hashes confirmam preservação dos demais módulos.
