# Versão 1.3.97

## Diagnóstico do log

A nova ocorrência não é uma ausência de peças tratada como erro. Após F12, o reconhecimento do número dos autos falhou antes de iniciar qualquer ação documental. O cabeçalho teve borda lida como dígito 1 junto ao foro; a releitura pelo controle sob o ponto capturou vários rótulos/campos juntos. A árvore já havia sido exposta, mas ainda não existia uma releitura dedicada à raiz. A recuperação em abrindo_autos também usava tentativas locais de três segundos, insuficientes para preparar Nova pesquisa.

## Correção

Guarda o identificador da árvore durante a preparação anterior ao reconhecimento. Se a leitura normal falhar, captura somente a faixa inicial dessa árvore e amplia três vezes para ler novamente o CNJ completo. Aceita apenas uma linha com o número completo exato e sem dígitos extras. Não usa o conteúdo do PDF, não remove o suposto dígito de borda e não presume que os autos pertencem à planilha apenas porque abriram.

Exige título dos autos e rótulo Processo no cabeçalho, árvore nativa conhecida, visível e habilitada, retângulo inalterado, mesmo PID e moldura ativa e ausência de sobreposição no ponto de leitura. Após a leitura, reconfirma foco, geometria e visibilidade. A identificação do contêiner comum da página e do campo permanece no caminho já existente.

O orçamento de recuperação de abrindo_autos passa a acompanhar o da pesquisa do Fluxo: até dez segundos por tentativa e trinta no total. Não acrescenta pausa fixa. Se a confirmação continuar inconclusiva, mantém as proteções e registra a ocorrência; a versão não promete superar qualquer indisponibilidade do SAJ.

A regra de ausência de sigilo/liberação permanece normal, com limpeza e próxima consulta. Não modifica o fluxo de assinatura aprovado na 1.3.96.

## Verificação

58 scripts passaram. O teste novo reproduz cabeçalho com foro fundido à borda e confirma a página pelo CNJ exato ampliado da raiz. Exercita o método real de F12, sem timeout ou repetição de F12. Rejeita número divergente, dígito adicional, outro programa, árvore movida ou encoberta, classe incompatível e título ausente. Exercita os testes de ausência existentes em cinco combinações de ações, com duas linhas consecutivas, limpeza, ausência registrada sem erro e sem recuperação desnecessária. Recuperação de cinco segundos em abrindo_autos passa em uma tentativa, sem corte aos três segundos.

Testes automatizados e simulações locais; validação desta leitura no SAJ real pendente. Históricos e bases aprovadas preservados. Versão 1.3.96 registrada como referência estável aprovada. Minutar avulso permanece separado.
