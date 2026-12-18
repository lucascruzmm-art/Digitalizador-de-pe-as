# Versão 1.4.6 — Zeros nos documentos e rolagem do Minutar

[Instalador no GitHub](https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/tag/v1.4.6) · [Alterações](docs/ALTERACOES_1_4_6.md)

A correção de um ou dois zeros iniciais aplica-se a **CPF/CNPJ**, após validar os dígitos verificadores. O número completo aparece na interface, sem modificar a planilha de origem. Não acrescenta zeros ao número do processo, conforme a correção solicitada pelo usuário.

O ícone oficial enviado pelo usuário está preservado em recursos/robo_sisbajud.png e incorporado ao executável, ao instalador, aos atalhos e à janela.

Minutar passa a manter a barra horizontal visível e as colunas com larguras legíveis. A rolagem permite acessar Valor da CDA e Resultado em janelas menores.

# Versão 1.4.5 — Janela de atualização

[Baixar instalador no GitHub](https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/tag/v1.4.5) · [Alterações](docs/ALTERACOES_1_4_5.md)

O download aparece em uma janela compacta sobre o robô, com porcentagem e barra de progresso. Fechar a janela ou clicar em Em segundo plano mantém o download. Cancelar interrompe e descarta o arquivo parcial. Ao concluir e verificar o arquivo, oferece Instalar agora ou Instalar depois. Clicar no número da versão reabre a janela. O aviso de conclusão aguarda o término do lote.

# Versão 1.4.4

[Baixar o instalador Windows](https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/tag/v1.4.4) · [Relatório das alterações](docs/ALTERACOES_1_4_4.md)

Vara/Juízo: volta a digitar o código fixo 76834, preservando o preenchimento rápido dos dados da planilha. Botão **Apagar histórico**, com confirmação, disponível em todas as funções. Processos de 19 ou 18 dígitos recebem um ou dois zeros iniciais.

Em Consultas, Nome validado tem indicador azul e Nome divergente tem indicador laranja. A divergência não colore a linha inteira; somente erros usam linha vermelha. O resultado do Nome não se repete em Detalhes.

# Versão 1.4.3 — Consultas, Minutar e tabelas padronizadas

[Baixar instalador Windows e conferir as alterações](https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/tag/v1.4.3).

[Relatório completo da versão](docs/ALTERACOES_1_4_3.md).

No **Minutar**, o CNPJ é sempre consultado pela **raiz**. Em **Consultas**, Relacionamento usa a raiz e Conferir nome usa o CNPJ completo; ambas marcadas fazem duas pesquisas independentes. As colunas Relacionamento e Nome mostram cada resultado.

Todas as tabelas oferecem caixas de seleção, intervalos com Ctrl/Shift e edição de campos. Minutar aceita as seis colunas em qualquer ordem, e os cabeçalhos num_proc/doc_exec passam a ser reconhecidos. Falecido e massa falida impedem protocolo; recuperação judicial permite seguir com anotação. Erros do site antes do envio têm três tentativas, sem repetir comandos já enviados sem confirmação.

# Consultas — versão 1.4.2 para teste

A função **Consultas** reúne **Relacionamento** e **Conferir nome**. Relacionamento continua marcado como padrão. Marque somente Conferir nome para consultar documentos sem gerar minuta, protocolo ou certidão. Com ambas marcadas, a mesma consulta confere o nome e verifica os relacionamentos; divergência não bloqueia relacionamento.

Para Relacionamento, use Processo e Documento. Para Conferir nome, acrescente **Nome do executado** (também aceita Nome ou Executado). A consulta de nome usa CPF/CNPJ completo. Ignora diferenças de maiúsculas, acentos, espaços e pontuação. Outras diferenças geram NOME DIVERGENTE; correspondência gera NOME VALIDADO. O relatório XLSX preserva nome esperado, nome encontrado e resultado da conferência. Leitura inconclusiva não é divergência; registra conferência não realizada e tenta seguir a lista. Pausa e retomada preservam os resultados e a pasta. Mudança de nome esperado ou modo de consulta impede reutilizar execução incompatível.

Validação: cinco cenários com páginas simuladas em Chromium (CPF, CNPJ completo, divergência, modo combinado com certidão e ausência de nome com avanço da lista); 17 testes de persistência, 15 de retentativas e oito de entrada passaram. Um teste adicional de pausa/retomada confirmou nomes recuperados, mesma pasta e somente o próximo documento consultado. Nenhum protocolo real foi enviado.

O instalador de teste está nos artefatos do workflow na branch consultas-piloto. Não publicado como Release estável; ainda requer validação no cartório.

# Piloto do instalador — versão 1.4.1

Esta branch prepara o instalador Windows com Python e bibliotecas incluídos e aviso de novas versões estáveis. O pacote piloto fica nos artefatos do workflow **Instalador piloto Windows**. Ainda depende de validação no computador do cartório antes da distribuição geral. Consulte [instruções do instalador](instalador/CONSTRUCAO.md).

# Robô Sisbajud TJSP — Integrado — Versão 1.4.0

## Minutar ordem integrado — 1.4.0

Minutar ordem passa a executar o motor Playwright finalizado enviado pelo usuário, origem ROB-STJ2 0.15.0. Reutiliza os seletores e a sequência de preenchimento, classificação, certidão, salvamento, protocolo e recibo. A interface principal recebe a tabela de seis colunas, modelo XLSX, edição na sessão, navegador compartilhado, senha protegida em memória e execução em thread própria, com pausa/retomada e canto do mouse. Mantém a Vara/Juízo 76834 e natureza Execução fiscal do motor recebido.

Selecione Minutar ordem, carregue a planilha, escolha a pasta, confira e selecione a aba de Minutas Pendentes pelo botão Verificar conexão. Use Iniciar lote ou Executar seleção. Senha no aplicativo é opcional quando o próprio site a preenche. Consulte [o guia de Minutar](minutar_sisbajud/README.md) para colunas, resultados e retomada.

Grava RESULTADO_MINUTAR.xlsx, PDFs em Com relacionamento/Sem relacionamento e diário incremental HISTORICO_MINUTAR.jsonl. Mantém sucesso confirmado mesmo se o retorno à lista falhar. Recibo pendente pode ser recuperado sem reenviar protocolo; comando sem confirmação suficiente fica para conferência. Não sobrescreve PDFs nem assume conclusão a partir de documento antigo sem histórico correspondente. A pasta possui trava para impedir execuções simultâneas.

Passaram 62 scripts de regressão, incluindo 19 testes do Minutar, e seis scripts de interface. O fluxo em Chromium usa páginas fictícias; a nova integração aguarda validação no cartório. Bases aprovadas, históricos das demais funções, três relatórios do relacionamento, Proporção, vinte tentativas e pausa pelo mouse preservados.



## Pausa pelo mouse em todas as funções do integrado — 1.3.100

Arrastar o mouse ao canto superior esquerdo da tela passa a solicitar pausa imediata em todas as funções disponíveis do integrado. O botão Continuar retoma a partir do processo interrompido. Mantém as etapas já confirmadas, os registros e as proteções existentes para ações cujo salvamento/protocolo ainda não pôde ser confirmado.

Aplica-se a Encerrar pendências/Transição, Juntar documento, Retirar sigilo de petições e decisões, Liberar peças, Alterar observação, Relacionamento e todas as combinações de Resultado, Transferência e Desbloqueio. A mudança é no acionamento pelo mouse; o botão Pausar das demais rotinas mantém seu comportamento aprovado. Parar continua sendo uma ação distinta.

O sinal de pausa é imediato e observado pelas verificações dos motores. Um comando já enviado ao aplicativo/site pode terminar antes de devolver o controle; a pausa não desfaz ações já despachadas. Ao retomar, continuam valendo as conferências do histórico, especialmente para juntada e protocolo incertos.

Corrige a janela de tempo no início SAJ que poderia apagar uma pausa recém-recebida. No desdobramento, pausa aparece como PAUSADO e entra no contador de pendentes, preservando a linha anterior e os registros da ordem. Se a última linha já foi confirmada e o lote concluiu, não cria uma pendência artificial.

Passaram 60 scripts de regressão, o teste da interface em seis funções SAJ, sete combinações de desdobramento e relacionamento, além do teste dos motores de desdobramento com pausa durante a segunda consulta e retomada só dessa linha. Os testes usam sistemas simulados; validação no cartório pendente. Históricos, três XLSX do relacionamento, Proporção e limite de vinte tentativas preservados.



## Relacionamento: pausa imediata, mesma pasta, três relatórios e Proporção — 1.3.99

No relacionamento, Pausar e o canto superior esquerdo do mouse interrompem a consulta atual. Continuar retoma esse processo e os seguintes na mesma pasta. Resultados concluídos e PDFs são preservados; não consulta novamente os concluídos. Parar encerra a pausa; Iniciar lote começa uma nova execução em outra pasta. As outras funções mantêm seu controle de pausa aprovado.

A pausa é cooperativa: o sinal é imediato e impede iniciar a próxima ação assim que observado. Esperas por elementos e pela certidão verificam o sinal em intervalos curtos; uma chamada de navegador já enviada pode concluir antes de retornar. O processo interrompido fica PAUSADO, sem ser contado como consulta concluída ou erro técnico. Ao continuar, reconstrói a pesquisa na aba escolhida para retomar o documento atual.

Os únicos relatórios XLSX automáticos da execução são RESULTADO_COM RELACIONAMENTO.xlsx, RESULTADO_SEM RELACIONAMENTO.xlsx e RESULTADO_TOTAL.xlsx. O total inclui pendentes, não aptos e erros; as duas partições contêm somente resultados confirmados. Mantém as abas Resultado e Detalhes, documentos como texto e arquivos individuais de controle. Não apaga arquivos de execuções antigas.

Proporção aparece na barra superior da lista e calcula 100 × quantidade SEM RELACIONAMENTO ÷ total de processos da lista, incluindo os ainda pendentes e não aptos no denominador. Lista vazia mostra 0,00%. Atualiza após consulta, carga e remoção. No avulso, aparece no resumo superior.

Verificados 100 testes unitários do componente, o script dos três XLSX, 13 testes do sinal compartilhado e cinco scripts de interface. Incluem pausa por botão/mouse, retomada na mesma pasta, preservação do registro, novo início em outra pasta e proporção em tela menor. O limite permanece vinte tentativas, com intervalos de três segundos. Validação no Sisbajud real pendente; históricos e referência aprovada 1.3.96 preservados.



## Relacionamento: máximo de 20 tentativas — 1.3.98

O relacionamento passa de 100 para 20 tentativas no total por processo, incluindo a primeira. Mantém três segundos entre tentativas (no máximo 19 intervalos). Aceita sucesso na vigésima tentativa. Após vinte falhas, registra LIMITE DE TENTATIVAS com o último motivo e segue para a próxima linha, reiniciando o contador. Erros cadastrais já classificados para seguir imediatamente mantêm esse comportamento.


**Versão 1.3.96 aprovada pelo usuário e referência estável atual.**

## Reconhecimento do processo pela raiz ampliada — 1.3.97

O novo log mostrou uma falha anterior à procura de peças: o OCR do cabeçalho juntou uma borda ao foro e a releitura capturou o contêiner inteiro. O robô não chegou a avaliar se havia sigilo ou liberação. Agora, se o cabeçalho não confirmar o CNJ, relê em tamanho triplo a primeira linha da árvore já exposta e exige o número completo exato. Confere título dos autos, rótulo Processo, árvore nativa visível e habilitada, geometria, foco, PID e contêiner antes de continuar. Não exclui dígitos ambíguos para forçar correspondência.

A recuperação após F12 ainda inconclusivo passa a ter o mesmo orçamento das consultas do Fluxo: até dez segundos por tentativa e trinta no total, terminando antes se a tela ficar pronta. Evita cortar Nova pesquisa em três segundos nessa fase.

Ausência de sigilo ou de peças aguardando liberação continua sendo resultado normal. Os testes exercitam limpeza e segunda linha em cinco combinações de ações. Mantém o retorno por Alt+L após assinatura e todas as demais regras aprovadas. Passaram 58 scripts. Esta correção aguarda teste no SAJ real; referência aprovada 1.3.96 e históricos preservados.

## Continuidade após assinatura e seleção mais rápida — 1.3.96

O usuário validou a janela Assinar e Liberar na 1.3.95, mas o log mostrou o foco remanescente em spForm após a assinatura. Agora o robô devolve o foco aos autos conhecidos e disponíveis, envia Alt+L diretamente e confirma que o campo Processo ficou vazio antes da próxima consulta. Dispensa a busca por imagem/OCR do botão Limpar nesse retorno. Uma liberação já concluída permanece registrada se houver falha de navegação; não repete assinatura para tentar limpar.

A recuperação desse retorno dispõe de até dez segundos por tentativa e trinta no total, encerrando antes assim que a tela estiver pronta. Um diálogo bloqueador continua impedindo o atalho. Não fecha indiscriminadamente spForm nem envia Alt+L na janela de assinatura.

Quando a ausência de peças sigilosas já foi conferida na árvore, evita repetir a preparação de foco antes da liberação. A seleção de todas as peças verifica os dois estados sem aguardar um segundo por imagem ausente e não faz pausa fixa após clicar. Mantém a confirmação da caixa marcada. A espera de oito segundos para o SAJ gravar permanece.

Passaram 57 scripts de regressão, incluindo dois processos consecutivos com assinatura, foco em spForm, retorno aos autos e Alt+L, além de rejeição de modal bloqueador. A continuação corrigida aguarda teste no SAJ real. Referência aprovada 1.3.94 e históricos preservados.

## Assinar e Liberar os Documentos nos Autos Digitais — 1.3.95

A liberação reconhece também o formulário Assinar e Liberar os Documentos nos Autos Digitais, sem classificá-lo como janela inesperada nessa rotina. Usa o botão nativo Assinar e liberar quando identificado e habilitado; caso não seja exposto, envia Alt+A somente na janela conferida do próprio SAJ. Mantém a assinatura selecionada e não altera Sigilo externo nem Polo para consulta.

A variante pode aparecer diretamente após pedir a liberação ou após o comando Alt+L do formulário anterior. Envia o comando de assinatura uma única vez e preserva a espera existente para o SAJ gravar. Se um dos formulários continuar aberto, não declara sucesso nem repete automaticamente o envio incerto. O fechamento específico de recuperação também reconhece esse formulário.

Passaram 56 scripts de regressão, incluindo variante direta/encadeada, clique/atalho, foco divergente, botão desabilitado e janela persistente. Referência 1.3.94 registrada como aprovada até o fluxo testado. Históricos, demais funções e Beta avulsa Minutar preservados; nova variante aguarda validação no SAJ real.

## Seleção antes do F12 e recuperação do Fluxo — 1.3.94

O log do cartório mostrou falha de reconhecimento da caixa após o primeiro Espaço, antes de enviar F12. O detector global dependia de pixels escuros e das cores de fundo branco/azul. Quando ele deixa de localizar a caixa depois da seleção, agora confere a mesma posição já identificada por borda e contraste, incluindo tique branco em caixa azul/escura. Continua exigindo evidência de marcação e não envia outro Espaço sobre caixa já marcada. Não presume seleção apenas porque a linha ficou azul.

A confirmação após cada Espaço pode aguardar até 1,5 segundo, retornando antes quando já conferida. Se a seleção continuar inconclusiva, o log registra coordenadas esperadas/atuais e estado, sem enviar F12 às cegas. Símbolos de expansão são rejeitados.

Na recuperação da pesquisa do Fluxo, cada tentativa tem até dez segundos e as três até trinta, evitando interromper Nova pesquisa antes de terminar no computador mais lento. Demais contextos mantêm seus prazos anteriores. Não acrescenta espera fixa a uma consulta já concluída.

Passaram 55 scripts, incluindo pixels em temas claro/azul/escuro e escalas 100%, 125%, 150% e 200%, seleção com um Espaço e recuperação de consulta que leva cinco segundos. Validação no computador do cartório pendente. Referência aprovada 1.3.91, relatórios XLSX e históricos preservados. Beta avulsa de Minutar permanece separada.

## Relatórios somente XLSX — 1.3.93

Todos os relatórios e opções de exportação passam a usar apenas Excel XLSX. Retira CSV do diálogo SAJ e elimina sua geração pelo exportador comum. Os relatórios das outras rotinas já eram XLSX; agora suas exportações e modelos também corrigem automaticamente uma extensão diferente digitada manualmente. A normalização ocorre antes das verificações que protegem a planilha de entrada.

Mantém a aba Resumo da execução com horários, tempos total e líquido e médias. Preserva leitura de entradas/históricos antigos CSV e os registros internos de controle. Não converte nem apaga arquivos existentes. Passaram 54 scripts de regressão e o teste dos cinco relatórios automáticos do relacionamento, todos XLSX. Referência aprovada 1.3.91; validação desta revisão pelo usuário pendente.

## Tempos nos relatórios de todas as funções SAJ — 1.3.92

O Excel recebe a aba Resumo da execução, mantendo Resultados e suas colunas. O CSV recebe os mesmos campos adicionais por linha. Inclui data/hora de início e término, tempo total e média total por processo, tempo líquido e média líquida, estado e quantidade de linhas finalizadas. As médias incluem erros e ausência de peças; excluem linhas interrompidas.

O total inclui pausas e paradas. O líquido acumula os períodos de execução, incluindo esperas normais pelo SAJ e recuperação automática. Continuar mantém o início original e acumula os períodos ativos; Iniciar lote reinicia as métricas. Em relatórios parciais, o término fica em aberto e a referência do relatório define o total até a exportação. Ao concluir, o término e os tempos ficam congelados. O rodapé identifica o tempo e a média líquidos.

Datas e durações do Excel usam valores nativos e formato [h]:mm:ss, inclusive acima de 24 horas. Históricos preservados; versão 1.3.91 registrada como referência aprovada. Passaram 53 scripts, leitura dos XLSX/CSV gerados e teste da interface no Windows em ambiente emulado. Validação da nova revisão pelo usuário pendente.

## Recuperação da navegação — 1.3.91

Quando Limpar não for localizado, admite Alt+L somente nos autos confirmados e sem diálogo sobreposto, conferindo depois o campo Processo vazio. Fechar ausente admite Alt+F nas páginas auxiliares conhecidas ou no modal ativo do próprio SAJ; confere o fechamento e pode usar o X apenas desse alvo. Nunca envia Alt+L de limpeza na janela de liberação nem fecha a moldura principal ou outro programa.

As ações pendentes podem ser tentadas até três vezes, com no máximo duas novas consultas do mesmo processo compartilhadas entre as funções. Preserva ações confirmadas e quantidades já salvas. Gravação enviada sem confirmação fica pendente de conferência e não é repetida. Falha apenas ao limpar recebe recuperação de navegação, sem transformar as ações concluídas em erro. Como última estratégia, pode fechar os autos e o Fluxo identificado, reabrir a pesquisa e reconfirmar o processo na próxima consulta. Sem Juntada, mantém Fluxo de Trabalho → Pesquisar → F12.

A recuperação local tem orçamento de dez segundos, com estratégias diferentes; conexão identificada mantém limite próprio de três minutos. Registra etapa, motivo, janela e geometria para diagnosticar o reconhecimento do rodapé. Passaram 52 scripts e testes de cliques/atalhos com controles do Windows em ambiente emulado. Históricos e referência aprovada 1.3.83 preservados; validação no SAJ real pendente.

## Ausências nos autos e Salvar das petições — 1.3.90

Sem Juntada, mantém Fluxo de Trabalho → Pesquisar → F12 na primeira abertura e Limpar nos autos nas seguintes. Reconhece a árvore ampliada do layout sem peças aguardando liberação pela estrutura do Windows. Ausência de sigilo ou de peças para liberar é resultado normal: registra e segue sem recuperação nem intervalos de seis segundos. Limpar é localizado no rodapé dos próprios autos; confere o campo vazio antes de consultar o próximo número.

No Cadastro de Petições, Salvar também pode ser identificado pelo comando nativo e seu estado habilitado. Se não encontrar o alvo em três leituras, confere cadastro, petição, protocolo e caixa desmarcada e envia Alt+S uma única vez. Nesse caminho recarrega a mesma petição para confirmar a retirada antes de contabilizá-la. Mantém salvamento individual e as conferências aprovadas. Referência aprovada 1.3.83 e históricos preservados; validação no SAJ real pendente.

## Foco na árvore antes de confirmar os autos — 1.3.89

Corrige a ordem da abertura: após F12, usa a rotina de clique na barra de rolagem ou no número da primeira linha antes da conferência dos autos. Expõe o topo da árvore para confirmar o CNJ da raiz quando o cabeçalho não fica legível; só então permite as ações e a rolagem habitual para procurar peças sigilosas. A recuperação também pode preparar esse foco. Ausência de peças aguardando liberação continua sendo constatação normal. Foram aprovados 50 scripts de regressão e testes de clique físico com controles do Windows, com e sem barra. Validação no SAJ real pendente; referência aprovada 1.3.83 e históricos preservados.

## Releitura dos campos sem bordas — 1.3.88

Quando o OCR incorpora a borda ao texto do foro, tenta nova leitura dos interiores dos dois controles do cabeçalho. Usa limites reais de controles distintos no mesmo SAJ, remove a margem das bordas e amplia os recortes; exige prefixo de 13 e foro de 7 dígitos exatos. Não transforma a string OCR removendo um dígito. Mantém validação do contêiner, foco e janela, diagnóstico, históricos e relatórios XLSX. Referência aprovada 1.3.83; validação no SAJ real pendente.

## Separador do cabeçalho no OCR — 1.3.87

O diagnóstico identificou OCR lendo a borda entre número e foro como um 1 extra. A conferência pode comparar os dois campos separadamente: 13 e 7 dígitos exatos, alinhados e próximos, com apenas um traço estreito entre eles. Apenso não integra o CNJ. Não altera dígitos nem aceita número/foro divergente. Mantém o contexto de autos e a confirmação do contêiner antes de agir. Históricos, XLSX e referência aprovada 1.3.83 preservados; validação no SAJ real pendente.

## Cabeçalho sem rótulo legível — 1.3.86

A leitura visual pode confirmar o CNJ completo na faixa do cabeçalho mesmo se o pequeno rótulo Processo não for reconhecido pelo OCR. Mantém título, número exato e contexto da janela. O painel Peças aguardando liberação não é necessário para reconhecer os autos ou pesquisar sigilo após rolar a árvore; sua ausência continua sendo resultado normal. O histórico passa a mostrar informações da leitura do cabeçalho quando não confirmado. Referência aprovada 1.3.83 e alterações de XLSX preservadas. Validação no SAJ real pendente.

## Abertura dos autos para sigilo e liberação — 1.3.85

Confere a seleção da linha consultada antes de F12. Corrige a leitura de campos Edit de outro processo no cabeçalho: quando GetWindowText retorna vazio, usa a leitura do controle. Reconhece o CNJ completo em um ou vários campos nativos, confirmando título, contêiner, visibilidade e número exato antes de agir nos documentos. Mantém relatórios XLSX, remoção de Modelo, históricos e referência aprovada 1.3.83. Validação no SAJ real pendente.

## Relacionamento: relatórios XLSX e remoção de Modelo — 1.3.84

Os relatórios RESULTADO_GERAL, SEM_RELACIONAMENTO e Processos_pendentes passam a XLSX, junto de RESULTADO.xlsx e ENTRADA_CONSULTADA.xlsx. Preserva números como texto, zeros à esquerda e retomada por históricos antigos CSV ou pelos novos XLSX. Retira o botão Modelo do relacionamento integrado, compacto e avulso. Históricos existentes e registro individual preservados. Referência aprovada 1.3.83; validação desta revisão no ambiente real pendente.

## Juntada: importação e reconferência — 1.3.83

Aguarda até três segundos por spForm vazio e sem botões somente durante importar o PDF correspondente, sem enviar teclas ao formulário transitório. Persistência ou Aviso genérico continuam gerando ocorrência. Após recuperação, confere o CNJ inteiro ou dividido em campos vizinhos (até quatro segmentos), e usa OCR local restrito ao cabeçalho quando a leitura nativa não confirmar. Exige o número completo exato; não importa no processo divergente. Não repete juntadas sem confirmação de salvamento. Referência aprovada 1.3.79 e históricos preservados; validação no SAJ real pendente.

## Ausência sem depender dos autos — 1.3.82

Remove a dependência restante do reconhecimento da janela/campo Processo dos autos para constatar ausência no modo isolado. Após a consulta confirmada e breve verificação existente, valida o mesmo SAJ ativo sem modal bloqueador e registra **Não havia pendência de transição de fila**, preparando a próxima consulta. Outro programa, bloqueio ou diálogo inesperado não viram ausência. Referência aprovada 1.3.79 preservada; validação no SAJ real pendente.

## Ausência de pendência — 1.3.81

A ausência confirmada é um resultado normal: **Não havia pendência de transição de fila**. No modo isolado, após a breve abertura existente, verifica a página acessível e a ausência da janela sem aguardar a confirmação do número nos autos por 20 segundos. Prepara Nova pesquisa pelo Fluxo e segue. Não há espera adicional de cinco segundos. Página não carregada ou obstruída mantém tratamento de falha. Referência aprovada 1.3.79 preservada; validação no SAJ real pendente.

## Encerrar pendência isoladamente — 1.3.80

Quando apenas Encerrar pendência está selecionado e o encerramento/fechamento da janela foi confirmado, não aguarda a confirmação do cabeçalho dos autos. Preserva o sucesso e prepara a próxima consulta pelo Fluxo e Nova pesquisa, sem passar por Limpar dos autos. Evita a espera e o erro de confirmação após uma transição já encerrada. Funções combinadas continuam exigindo confirmação dos autos. A moldura principal conhecida do SAJ deixa de ser confundida com um modal inesperado. Referência aprovada 1.3.79 mantida; validação desta revisão no SAJ real pendente.

## Pendências e Prazos na liberação — 1.3.79

Habilita a dispensa da janela Pendências e Prazos também na liberação e nas demais ações dos autos quando Encerrar pendência está desmarcado. Fecha sem selecionar nem encerrar pendências. Reconhece o título completo Pendências e Prazos do Processo durante a recuperação e dispensa a janela antes de tentar acessar os autos bloqueados. Mantém o tratamento próprio quando Encerrar pendência está selecionado. Históricos, interface e três tentativas de liberação preservados. Validação no SAJ real pendente.

## Novas tentativas de liberação — 1.3.78

Liberar peças passa a tentar até três vezes no mesmo processo antes de registrar a falha definitiva. Entre tentativas recupera a tela, reconsulta e reconfirma o processo, preservando outras ações concluídas. Aguarda até cinco segundos quando o formulário transitório spForm ainda está construindo a janela de liberação. Reconhece Aplicação não conectada como perda de conexão, usando a recuperação já existente. Parada manual e impossibilidade de restabelecer a tela mantêm a interrupção. Históricos e interface preservados; validação no SAJ real pendente.

## Janela de liberação — 1.3.77

Corrige o monitor que interrompia a janela prevista **Liberar os Documentos nos Autos Digitais**. Reconhece o formulário nas etapas de abertura, Alt+L e espera de gravação. Se continuar aberto após a espera, registra falha; a recuperação pode fechar apenas esse formulário pelo X antes de preparar a próxima consulta. Mantém avisos compactos, históricos e referência aprovada 1.3.75. Validação no SAJ real pendente.

## Avisos compactos — 1.3.76

Padroniza conclusão, lista encerrada, emergência, indisponibilidade do SAJ e escolha de continuação: cabeçalho azul SAJ, corpo branco, texto mais legível e botões hierarquizados. Remove a largura mínima antiga de 640 pixels; o tamanho acompanha o conteúdo, a partir de 400 pixels. Mantém sobreposição, fechamento e comandos existentes. Referência aprovada: 1.3.75.

## Recuperação visual do editor — 1.3.75

Corrige a ocorrência "Editor da observação não identificado para uma nova tentativa". Quando o editor não expõe uma janela nativa própria, usa o título e o botão Fechar pelas referências visuais, conferindo o vínculo com o SAJ ativo. Fecha e reabre Editar no mesmo processo, até três tentativas; se não conferir, registra a falha e fecha o editor antes de preparar o próximo processo. Não depende de Esc. Mantém os históricos e demais regras. Extraia a pasta completa e abra iniciar.bat. Validação no SAJ real pendente.

## Editor de observação e nova tentativa — 1.3.74

Corrige a falha intermitente de preenchimento/conferência do texto. Identifica o campo multilinha nativo da janela **Observação** do mesmo SAJ, confirma o foco e lê o conteúdo completo antes de salvar. Não depende da cor de um pequeno ponto do campo quando o controle nativo está disponível.

Se o texto não conferir, usa **Fechar → Editar no mesmo processo → preencher/conferir novamente**, com limite total de **3 tentativas**. Cada reabertura busca o campo e a janela novos. Nas novas tentativas usa escrita Unicode dirigida ao controle, sem depender do clipboard, notificando o formulário para habilitar Salvar. Controles sem acesso nativo conservam a conferência visual/cópia.

Se continuar sem conferir, não aciona Salvar: registra a ocorrência, fecha o editor pelo botão **Fechar** e prepara a próxima consulta. Não depende mais de Esc para fechar esse editor. Se outra janela bloquear a recuperação, permanecem os limites e a pausa por impossibilidade de confirmar o contexto.

Baixe a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.74**. Históricos, seleção aprovada e demais motores preservados. [Mudanças e validação](docs/VALIDACAO_1_3_74.md). Validação no SAJ real pendente.

## Confirmação da limpeza de observação — 1.3.73

Corrige o monitor que interrompia a janela **Confirmação** depois de clicar em Limpar. O SAJ pode desenhar a pergunta sem expor texto nativo ao Windows. Nas etapas **limpar observação anterior** e **confirmar limpeza**, essa janela agora é esperada mesmo com o texto nativo vazio. O fluxo aprovado continua clicando em **Sim → Editar → preencher/conferir → Salvar → Fechar**.

Mantém a seleção da 1.3.72, que o usuário confirmou. A correção foi testada no Windows emulado com monitor ativo, cliques reais, colagem de texto com acentos/quebra de linha, leitura do campo e próxima pesquisa somente após gravar e fechar.

Baixe a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.73**. Históricos e referência aprovada preservados. [Detalhes e validação](docs/VALIDACAO_1_3_73.md). Validação do fluxo completo no SAJ real pendente; registros anteriores abaixo.

## Caixa do processo separada do SubFluxo — 1.3.72

Corrige a conferência depois do primeiro Espaço: o ícone **+/−** do cabeçalho SubFluxo, quando azul, podia ser contado como uma segunda caixinha. Agora o detector distingue esse ícone da caixa do processo e acompanha a mesma caixa enquanto confere a seleção.

O comportamento informado pelo usuário foi mantido: **com cabeçalho de SubFluxo ainda sem foco, o primeiro Espaço seleciona o cabeçalho e o segundo marca a caixa; sem esse cabeçalho, o primeiro já marca**. A caixa é conferida após cada tecla. Se já estiver marcada, não recebe Espaço. Duas caixas reais antes de selecionar continuam gerando ocorrência; o robô não escolhe uma arbitrariamente.

Abra **iniciar.bat na raiz da pasta completa** e confira **Versão 1.3.72**. O Histórico registra `Consulta SAJ 1.3.72` e `SubFluxo separado`. Históricos e referência aprovada preservados. [Detalhes e validação](docs/VALIDACAO_1_3_72.md). Teste no SAJ real pendente; registros anteriores abaixo.

## Foco do Fluxo e seleção com conferência — 1.3.71

A seleção do processo agora faz **um Espaço → confere a caixa → segundo Espaço apenas se continuar desmarcada na mesma linha**. Se já estiver marcada, não envia Espaço. A regra é igual para fundo branco e azul. Mantém o recurso existente de um clique central se os dois Espaços falharem, com nova conferência e sem acionar Limpar/Editar se a marcação não for comprovada.

A checagem de foco reconhece o Fluxo como painel interno/MDI da janela principal. Após Alt+C, aguarda até **5 segundos** pelo retorno do foco antes de enviar teclas. A leitura opcional do rodapé continua aguardando durante essa transição no prazo da consulta. Uma janela Aguarde sem botões e sem mensagem de erro é esperada apenas na consulta. Outros programas e diálogos não recebem teclas.

Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.71**. O Histórico registra também `Consulta SAJ 1.3.71`. Históricos e referência aprovada 1.3.65 preservados. [Detalhes e validação](docs/VALIDACAO_1_3_71.md). Teste no SAJ real ainda pendente; registros anteriores abaixo.

## Consulta do Fluxo e nome das certidões — 1.3.70

A consulta compartilhada pelas rotinas SAJ passa a confirmar **Mostrando 1 de 1** pelo texto do Windows, pela referência visual ou, quando necessário, por OCR local. A procura do rodapé acompanha a linha do resultado, sem a antiga faixa inferior fixa. Continua exigindo linha disponível, contagem única e confirmação da caixa marcada antes de limpar/editar a observação. **Nova pesquisa** é localizado na janela ativa do SAJ, com preferência pelo botão nativo e pelo painel Pesquisar quando houver duplicatas.

Para mudar o texto da planilha, marque **Alterar observação**. **Liberar peças** é uma função independente; marcar só essa caixa não altera observações. Os nomes das funções selecionadas são registrados ao conferir a planilha e iniciar o lote.

As novas certidões de relacionamento usam **somente o número do processo.pdf**, sem prefixo, e o Histórico informa o caminho salvo na pasta da execução. Importa certidões antigas prefixadas sem renomear/apagar o original.

Baixe a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.70**. A referência aprovada **1.3.65** e os históricos são preservados. [Mudanças e validação](docs/VALIDACAO_1_3_70.md). Validação em SAJ/Sisbajud real pendente; registros anteriores abaixo.

## Continuidade e janelas inesperadas do SAJ — 1.3.69

Nas rotinas **SAJ do integrado**, o padrão passa a ser **anotar a ocorrência, recuperar a tela e continuar**. O robô examina janelas nativas do SAJ considerando a etapa atual, dispensa mensagens por um botão identificado e guarda mensagem, processo, etapa e captura local em `ocorrencias_saj`. Uma janela prevista, como o importador de PDF, mantém seu tratamento próprio. Ações confirmadas são preservadas; uma juntada sem confirmação fica pendente.

A limpeza tem limite de **30 segundos**; a recuperação local tem **3 tentativas de até 10 segundos**; uma etapa sem avanço tem limite de **90 segundos**. Quando identifica perda de conexão, tenta restabelecer a tela por até **3 minutos**. Se não puder confirmar o contexto, a sessão terminar ou o histórico essencial não puder ser gravado, interrompe com aviso sobreposto e mantém as opções de **Continuar**. Um erro em uma função permite tentar outras funções independentes depois de recuperar e reconfirmar o processo. No Resultado aparece **Erro SAJ | Processo pendente**; a causa fica no Histórico.

Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.69**. A **1.3.65 permanece como referência aprovada**; a revisão atual aguarda validação em uso real. [Mudanças e validação](docs/VALIDACAO_1_3_69.md). Os diagnósticos ficam na máquina e não são enviados automaticamente. Relacionamento e desdobramento mantêm seus motores e regras. Registros anteriores abaixo.

## Pausar, continuar, emergência e aviso de conclusão — 1.3.68

No integrado, o antigo Retomar lote passa a ser **Pausar / Continuar**. Ao pausar, o robô termina e registra o processo atual, suspende antes do próximo e mostra qual será o seguinte. Iniciar lote e Executar seleção ficam desabilitados durante a pausa. **Parar** mantém a solicitação de interrupção; após uma interrupção, Continuar oferece repetir o último processo ou seguir ao próximo. **Repetir erros** continua disponível para novas tentativas dos casos com ocorrência. Executar seleção também aceita várias linhas no SAJ.

Mover o mouse para o **canto superior esquerdo da tela principal** solicita parada de emergência, mesmo com outra janela em primeiro plano. Os motores respeitam o sinal nos seus pontos de verificação; operações já em andamento precisam devolver o controle. Depois do encerramento, uma janela oferece **Iniciar lote do começo** ou **Continuar...**; ao continuar, escolha **Repetir último processo** ou **Seguir para o próximo**. O fail-safe original do PyAutoGUI permanece ativo no SAJ.

Ao terminar a lista da execução, aparece **Lote concluído**, centralizado e sobreposto às outras janelas do Windows, até clicar em OK. O aviso orienta conferir os resultados e ocorrências. Pausa, emergência, interrupção e impossibilidade de continuar não geram aviso de conclusão. As funções de SAJ, relacionamento e desdobramento usam os mesmos controles.

Iniciar lote do começo percorre toda a lista carregada. Continuar uma pausa conserva o lote e o avanço; Repetir erros conserva o tratamento próprio de erros. Ao repetir explicitamente o último processo, o SAJ prepara novamente suas ações e o relacionamento consulta novamente esse documento, preservando os históricos das demais linhas. O desdobramento continua aplicando seu histórico de ordens e os comandos disponíveis na página. Os dados/configurações do lote pausado precisam permanecer compatíveis; use Parar para encerrar a pausa antes de conferir outra lista ou iniciar outro lote.

Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.68**. A referência aprovada continua sendo a 1.3.65; esta revisão aguarda validação em uso real. [Validação e detalhes](docs/VALIDACAO_1_3_68.md). Registros anteriores abaixo.

## Relacionamento: lotes grandes e retomada — 1.3.67

Cada resultado é confirmado em um **registro individual recuperável**, antes de seguir ao próximo processo. O Excel/CSV consolidado é atualizado **a cada 20 resultados ou 60 segundos**, além da parada e do encerramento. Um temporizador atualiza o relatório durante consultas demoradas. A interface recebe somente as linhas alteradas e mantém os contadores por índices; seleção e barras foram preservadas.

Se o Excel estiver ocupado, o robô anota que o relatório está pendente, mantém os resultados no registro individual e continua as consultas. Tenta atualizar o relatório novamente no intervalo e ao finalizar. Se o próprio registro individual não puder ser gravado, interrompe com o motivo indicado no Histórico, pois não há como preservar o progresso.

Após um encerramento inesperado, selecione **a mesma planilha e a mesma pasta de resultados**, clique em **Conferir planilha**, verifique a conexão e use **Retomar lote** ou **Retomar erros**. A última execução pendente correspondente é recuperada, inclusive os resultados posteriores ao último Excel. **Iniciar lote** inicia uma nova consulta. Históricos CSV anteriores continuam compatíveis. No avulso, a recuperação ocorre ao carregar a planilha; use Executar pendentes para continuar. Para uma nova rodada no avulso, remova os históricos selecionados no botão Históricos.

Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.67**. Mantém as regras do Sisbajud, correção do zero à esquerda e demais motores. Testes com 5.000 resultados simulados e 1.000 PDFs fictícios; validação desta revisão em uso real pendente. A referência aprovada continua sendo a **1.3.65**. [Validação e detalhes](docs/VALIDACAO_1_3_67.md). Registros anteriores abaixo.

## Restauração de zero à esquerda — 1.3.66

Na conferência da planilha de relacionamento, um **CPF com 10 dígitos** ou **CNPJ com 13 dígitos** recebe **um zero à esquerda** quando os dois dígitos verificadores do documento completo conferem. A mesma regra vale ao editar Documento e na revalidação antes de consultar. O número corrigido aparece na lista e nos novos relatórios e é usado na consulta; o valor recebido fica registrado nos detalhes. Funciona no integrado e no avulso, para Excel e CSV.

Se o candidato não conferir, a linha continua **NÃO APTO** e é ignorada. Outros tamanhos, sinais e notação científica em texto não recebem preenchimento automático. Documentos que já têm 11/14 dígitos mantêm o tratamento anterior; um processo inválido ou numérico no Excel continua exigindo correção própria. O arquivo Excel/CSV de origem fica intacto, e os históricos existentes são preservados.

Atualize a **pasta completa**, abra **iniciar.bat na raiz**, confira **Versão 1.3.66** e clique em **Conferir planilha** para recarregar os documentos. A **1.3.65 permanece como referência aprovada**; esta alteração aguarda validação em uso. [Validação e detalhes](docs/VALIDACAO_1_3_66.md). Registros anteriores abaixo.

## CPF/CNPJ inexistente na Receita Federal — 1.3.65

Quando o Sisbajud informar que o **CPF/CNPJ é inexistente na base de dados da Receita Federal**, o robô registra **CPF/CNPJ INEXISTENTE**, preserva a mensagem original nos detalhes e **segue ao próximo processo, sem repetir a consulta**. A ocorrência entra no contador de erros e em Retomar erros. Não gera certidão nem registra SEM RELACIONAMENTO, porque não houve consulta concluída do documento.

O aviso de **situação cadastral não regular/ativa** continua apenas informativo e permite concluir a consulta, conforme a 1.3.64. Mantém erros de CPF/CNPJ inválido e cadastro/RFB, 3 segundos/20 tentativas para falhas temporárias, históricos, exibição adaptável e demais motores.

A alteração é compartilhada pelo integrado e pelo avulso. Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.65**. [Validação e detalhes](docs/VALIDACAO_1_3_65.md). Registros anteriores abaixo.

## Situação cadastral informativa — 1.3.64

O aviso **“CPF/CNPJ informado não está com a situação cadastral regular/ativo na Receita Federal”** é informativo. O robô dispensa o aviso quando houver botão de fechamento identificado e **continua a mesma consulta até ler a quantidade de relacionamentos**, independentemente da cor do painel. Esse aviso também é reconhecido em alerta nativo e não aparece como erro, pendência ou observação na planilha de resultados.

Com quantidade positiva, registra **COM RELACIONAMENTO**. Com zero, segue a geração/validação da certidão e registra **SEM RELACIONAMENTO**. O aviso sozinho não comprova qualquer resultado. Erro real de cadastro/RFB, CPF/CNPJ inválido e excesso de requisições continuam com seus tratamentos próprios; as tentativas temporárias permanecem em **3 segundos / 20 tentativas por processo**.

A correção é compartilhada pelo integrado e pelo avulso. Exibição adaptável, históricos, juntada NEGATIVO 938 e demais motores foram preservados. As propostas da auditoria de continuidade e “Todas as pendências” não foram implementadas nesta revisão.

Atualize a **pasta completa** e abra **iniciar.bat** na raiz. Confira **Versão 1.3.64** no topo. [Validação e detalhes](docs/VALIDACAO_1_3_64.md). Registros de versões anteriores abaixo.

**Documentação da versão anterior:** [Relatório de alterações 1.3.61 → 1.3.63](docs/RELATORIO_ALTERACOES_1_3_63.md). O manual completo e os modelos de planilha foram fornecidos em pacote separado.

Para abrir esta versão, extraia a pasta completa e execute **iniciar.bat** na raiz; confira **Versão 1.3.64** no topo. O módulo exibicao_adaptavel.py é carregado automaticamente.

## Relacionamento: ocorrências, tentativas e exibição — 1.3.63

- **Erro de cadastro na RFB/Receita Federal** e **CPF/CNPJ inválido apontado pelo Sisbajud:** registra a ocorrência e a mensagem original e segue ao próximo processo, sem repetir esse documento.
- Outros avisos, excesso de requisições, demora/ausência de tabela ou quantidade não reconhecida: **3 segundos** entre tentativas, até **20 tentativas no total por processo**, incluindo a primeira. Uma resposta válida na vigésima é aceita. Após a vigésima falha, registra **LIMITE DE TENTATIVAS**, com o último erro, e continua. O contador reinicia no próximo processo. Falhas temporárias ao reconstruir a pesquisa também consomem o limite.
- Resultados dessas falhas não são SEM RELACIONAMENTO e não geram certidão negativa. Continuam disponíveis na aba Detalhes/CSV, no contador de erros e em Retomar erros.
- Os painéis do **integrado — SAJ, desdobramento e relacionamento —** agora usam a apresentação compacta nas janelas baixas ou com escala maior: no SAJ, os cartões viram um resumo em linha; nos painéis Sisbajud, conexão e seletor ficam juntos. Os comandos ocupam uma faixa menor. A lista e suas barras vertical/horizontal continuam acessíveis; em janela maior, voltam os cartões completos. Seleção, aba e dados permanecem.

Parar continua disponível durante a espera. A saída da rotina, login expirado ou impossibilidade de reconstruir uma pesquisa vazia continuam interrompendo a execução quando não há como seguir. A atualização não apaga históricos, preserva a edição dos documentos e mantém **NEGATIVO → 938** na juntada. Atualize a **pasta completa**. Testes usam páginas fictícias; validação em uso real pendente. As regras acima prevalecem sobre os registros históricos abaixo.


## Juntada: NEGATIVO com código 938 — 1.3.62

**NEGATIVO → 938** agora é aceito na juntada de PDF, pela coluna **Status** ou **Observação**. A leitura da planilha, a edição do status na interface e a revalidação da linha usam a mesma associação. São aceitas diferenças de maiúsculas/minúsculas e espaços nas extremidades.

| Classificação na planilha | Código padrão |
|---|---|
| NEGATIVO | 938 |
| IRRISÓRIO | 938 |
| SEM RELACIONAMENTO | 938 |
| PARCIAL | 939 |
| INTEGRAL | 939 |

Se Status e Observação estiverem presentes, Status continua classificando o documento; a Observação própria mantém o texto livre. A alteração manual do código continua disponível. Atualize a **pasta completa**. A atualização não apaga os históricos nem modifica as regras de desdobramento e relacionamento.

Verificação com planilhas fictícias e interface Windows emulada; conferência desta revisão no SAJ real pendente. Detalhes em [docs/VALIDACAO_1_3_62.md](docs/VALIDACAO_1_3_62.md). As seções seguintes registram versões anteriores.

## Relacionamento: entrada flexível e edição — 1.3.61

A referência aprovada passa a ser a **1.3.60**, incluindo a exibição adaptável, conforme aprovação do usuário. A 1.3.61 acrescenta as alterações do relacionamento:

- Mantém os cabeçalhos **Processo / Número do Processo** e **Documento**.
- Carrega todas as linhas preenchidas, mesmo quando um documento tem quantidade inadequada de dígitos, está vazio ou contém um valor não utilizável. A linha fica como **NÃO APTO**, com o motivo no Resultado/Detalhes, e não é enviada à consulta. As linhas válidas continuam.
- Aceita células numéricas de Documento sem rejeitar a planilha inteira. Não inventa zeros à esquerda: valores curtos ou longos ficam para correção. Mantém a exigência de CPF completo com 11 dígitos ou CNPJ completo com 14 dígitos para consultar, sem acrescentar validação matemática nova. Um processo numérico no Excel fica pendente de confirmação como texto, pois pode ter perdido precisão.
- **Processo e Documento editáveis** na interface integrada e na avulsa: dois cliques ou F2 na célula; Enter/Tab salva, Esc cancela. Após corrigir, a linha é reavaliada e volta a PENDENTE se estiver apta.
- As alterações valem na sessão e nos relatórios novos; o arquivo de entrada permanece intacto. Uma alteração efetiva reinicia os resultados dos processos afetados e a retomada do lote, evitando reaproveitar histórico de dados anteriores. Confirmar uma célula sem mudança preserva seu resultado.

Mantém a regra de múltiplos executados: a seleção de uma linha não permite consultar separadamente um documento de processo com documentos distintos. As linhas inaptas continuam identificadas individualmente no relatório. Histórico do desdobramento e suas rotinas financeiras permanecem preservados.

24 testes de entrada/serviço/consulta com dados fictícios e verificações da interface Windows emulada, incluindo edição no integrado/avulso e regressão de seleção, consulta e retomada. Validação desta revisão no Sisbajud real pendente. Atualize a **pasta completa**.

Detalhes em [docs/VALIDACAO_1_3_61.md](docs/VALIDACAO_1_3_61.md). As seções abaixo são registros das versões anteriores.

## Teste de exibição adaptável — 1.3.60

**A versão funcional aprovada permanece a 1.3.59**, disponível [neste download](https://github.com/lucascruzmm-art/Digitalizador-de-pe-as/archive/cf5c90a8245903ee939df52939e0449a5547411d.zip). A opção Sem restrição de período foi confirmada pelo usuário. Registro em [docs/APROVACAO_1_3_59.md](docs/APROVACAO_1_3_59.md).

A **1.3.60 é uma versão de teste da apresentação**:

- A janela inicial usa a área útil do monitor, reservando margem para bordas e barra de tarefas.
- Em janelas baixas ou com fontes maiores, usa controles compactos e um resumo em linha para liberar espaço à lista. Os botões de execução podem ocupar duas linhas quando necessário.
- Ao ampliar a janela, restaura a apresentação completa. Mantém rolagem na lista e nas funções laterais.
- Mantém seleção de processos, datas, funções marcadas e estado dos botões durante o redimensionamento.

**Motores, regras e histórico da 1.3.59 preservados.** Todos os arquivos dos módulos operacionais são idênticos aos aprovados; o histórico não é zerado. A nova janela identifica o teste de exibição no título. Os logs dos motores continuam identificando a versão funcional 1.3.59.

Verificações: 12 combinações de tamanho e escala de fontes simulada, quatro testes de geometria e regressão da interface de período. Nenhuma ordem judicial foi executada. Aguarda conferência da exibição no notebook e no computador do cartório. Atualize a **pasta completa**, incluindo `exibicao_adaptavel.py`.

Detalhes em [docs/VALIDACAO_1_3_60.md](docs/VALIDACAO_1_3_60.md). As seções abaixo registram as versões anteriores.

## Regras das funções e consulta sem período — versão 1.3.59

Mantém somente as três caixas **Resultado, Desbloqueio e Transferência**. A caixa Negativos não foi adicionada.

| Classificação | Função que autoriza a operação | Comportamento |
|---|---|---|
| Negativo | Resultado | Com não-resposta: cancela as não-respostas, protocola e salva o recibo. Sem não-resposta: salva somente o PDF do resultado. Sem Resultado: nenhuma ação ou PDF. |
| Irrisório | Desbloqueio | Desbloqueia contas verdes, cancela não-respostas, protocola e salva recibo. Sem Desbloqueio: só salva o PDF se Resultado estiver marcado; não cancela não-respostas. |
| Parcial / Integral sem excesso | Transferência | Transfere contas verdes, cancela não-respostas, confirma agência 1897, protocola e salva recibo. Sem Transferência: só salva o PDF se Resultado estiver marcado; não cancela não-respostas. |
| Integral com excesso | Regra geral | Nunca altera a ordem nem salva PDF. Registra **Valor excedente \| Pendente de desbloqueio**. |

Os limites também valem ao retomar pelo histórico: uma função desmarcada não provoca recuperação de recibo em uma execução sem Resultado. As ordens não abrangidas permanecem pendentes; falhas individuais são registradas e o lote continua. Não clica em Aprovar Protocolo.

**Sem restrição de período:** nova caixa abaixo das datas. Marcada, desabilita os campos e consulta sem datas; desmarcada, conserva as datas anteriores e exige período válido. A preferência fica salva. O robô limpa e confere filtros anteriores antes da pesquisa sem período, inclusive ao reconstruir a consulta.

Textos: **Resultado Salvo** para negativos; **Resultado Salvo | Sem Desbloqueio** para irrisórios apenas consultados; **Resultado Salvo | Sem Transferência** para parcial/integral apenas consultados. Operações concluídas mantêm **Valor desbloqueado/transferido | Recibo Salvo | Pendente de conferência**. Cores e contagem somente para múltiplas ordens permanecem.

Atualize a **pasta completa da 1.3.59**. O histórico **não é zerado** pela atualização. Para repetir testes após cancelar as ordens no site, pare o robô, exclua `HISTORICO_DESDOBRAMENTO.json` da pasta de resultados e use **Iniciar lote**.

Testes automatizados com dados fictícios e teste da interface Windows em ambiente emulado; validação desta versão no Sisbajud real pendente. Detalhes em [docs/VALIDACAO_1_3_59.md](docs/VALIDACAO_1_3_59.md).

As seções abaixo registram comportamentos das versões anteriores; em caso de diferença, prevalecem as regras da 1.3.59 acima.

## Segunda confirmação do depósito — versão 1.3.58

Depois de informar a agência **1897** e confirmar, se **Protocolar** ainda não estiver ativo e **Salvar** continuar habilitado, o robô salva novamente. Quando a janela de depósito reabre, confere o 1897 já preenchido e clica em **Confirmar**, sem redigitar. Aguarda Protocolar habilitado e segue: **Protocolar → Confirmar → Gerar recibo → salvar PDF**.

O caminho aceita até dois cliques em Salvar e confirma a janela reaberta antes de considerar qualquer Protocolar ao fundo. Se o site não liberar a etapa, registra a ocorrência e continua o lote conforme as regras existentes. Desbloqueios, cancelamentos de não-respostas, modo somente Resultado, excesso, histórico, cores e textos permanecem preservados.

**32 testes direcionados com dados fictícios aprovados**; validação no Sisbajud real ainda pendente. Atualize a **pasta completa da 1.3.58**. Detalhes em [docs/VALIDACAO_1_3_58.md](docs/VALIDACAO_1_3_58.md).

## Cancelar não-respostas — versão 1.3.57

Com **Desbloqueio e/ou Transferência selecionados**, o robô escolhe **Cancelar** no campo Ação de cada instituição cuja resposta atual é **(98) Não-Resposta**. Abre os painéis correspondentes e percorre a página. Não escolhe Retirar nem usa o Cancelar da ordem inteira.

- Irrisório: desbloqueia as contas verdes quando Desbloqueio está selecionado e cancela as não-respostas.
- Parcial/integral sem excesso: transfere as contas verdes quando Transferência está selecionada e cancela as não-respostas.
- Negativo, ou categoria cuja função financeira correspondente está desmarcada: cancela/protocola apenas as não-respostas, sem desbloquear/transferir valores. Preserva o PDF original na pasta da execução e salva o recibo administrativo em `recibos_cancelamento/`.
- **Integral com excesso:** somente PDF do resultado; não escolhe Cancelar, Desbloquear nem Transferir.
- **Somente Resultado:** continua apenas consultando e salvando o PDF, sem cancelar/protocolar. Esse limite foi confirmado pelo usuário.

As ações são conferidas antes de salvar/protocolar. A identificação usa o resultado atual da instituição, não apenas a cor: não cancela uma resposta antiga 98 quando a linha mais recente já trouxe outra resposta. Mantém cinzas fora das ações. As não-respostas canceladas entram na assinatura e no histórico da mesma ordem.

A agência continua **1897**, digitada pelo teclado. Se Confirmar depósito já liberar Protocolar, segue sem novo Salvar. Se a página mantiver Salvar habilitado após apenas registrar os dados, salva a minuta uma vez e depois protocola.

Textos e cores permanecem os combinados. Cancelamentos sem operação de valor mantêm **Resultado Salvo**, **Resultado Salvo | Sem Desbloqueio** ou **Resultado Salvo | Sem Transferência**, conforme a classificação. Não usa Valor desbloqueado/transferido para um cancelamento administrativo. Aprovar Protocolo permanece reservado ao humano.

**Para refazer a lista de testes:** com o robô parado e as ordens anteriores canceladas no site, exclua `HISTORICO_DESDOBRAMENTO.json` da pasta de resultados e use **Iniciar lote**. O histórico não é apagado automaticamente ao atualizar.

53 cenários direcionados aprovados, com dados fictícios. Duas estruturas recebidas também foram inspecionadas localmente: cinco não-respostas identificadas na ordem que as continha. Nenhuma ação foi enviada à sessão real. A nova etapa aguarda validação do usuário no Sisbajud. Atualize a **pasta completa da 1.3.57**. Detalhes em [docs/VALIDACAO_1_3_57.md](docs/VALIDACAO_1_3_57.md).

As seções seguintes registram as versões anteriores.

## Agência pelo teclado e histórico removível — versão 1.3.56

O robô agora clica no campo **Agência para depósito** e digita **1897 tecla a tecla**, em vez de substituir diretamente o valor. Confere o número antes e depois de sair do campo com Tab. Localiza o input dentro do mesmo campo Material do rótulo da agência, evitando depender apenas de associações de IDs entre a página e a janela. Aguarda Confirmar habilitado; não força botão desabilitado. O restante segue Confirmar depósito → Protocolar → Confirmar protocolo → Gerar Recibo → salvar PDF, sem repetir Salvar quando Protocolar já está ativo.

### Histórico para controlar novas rodadas

O arquivo de controle fica na **pasta de resultados escolhida**:

`HISTORICO_DESDOBRAMENTO.json`

Ele fica ao lado das pastas Execucao_001, Execucao_002 etc., e seu caminho aparece no Histórico do aplicativo. Enquanto existir, mantém o controle de ordens e recibos e protege contra repetição de tentativas incertas.

Para refazer a mesma planilha após cancelar as ordens no Sisbajud:

1. Pare o robô.
2. Exclua **HISTORICO_DESDOBRAMENTO.json** da pasta de resultados escolhida.
3. Use **Iniciar lote**.

Sem esse arquivo, o robô consulta os processos novamente e executa as ações permitidas pelos dados e comandos atuais do Sisbajud. Os PDFs e as pastas anteriores permanecem preservados. O arquivo é recriado automaticamente.

Nesta versão o histórico antigo oculto no perfil não é importado, conforme a autorização do usuário para repetir os testes após cancelar os desbloqueios anteriores. A lista de juízes continua salva em Configurações e não é apagada ao excluir o histórico de ordens.

26 testes direcionados aprovados, incluindo campo que rejeita preenchimento direto, fluxo completo por teclado, campos Material com IDs inconsistentes, retomadas e exclusão do histórico seguida de nova execução. Dois modais recebidos foram inspecionados; seus inputs tinham sido removidos pela sanitização do diagnóstico, então a reprodução estrutural local reconstruiu controles fictícios. Não houve operação na sessão real do Sisbajud. A transferência aguarda validação do usuário. Atualize a **pasta completa da 1.3.56**. Detalhes em [docs/VALIDACAO_1_3_56.md](docs/VALIDACAO_1_3_56.md).

As seções seguintes registram as versões anteriores.

## Agência para depósito nas transferências — versão 1.3.55

O desbloqueio da 1.3.54 foi aprovado pelo usuário. Esta revisão ajusta a transferência à janela apresentada pelo Sisbajud: **Dados para Depósito Judicial (Transferência)**. O número **1897** é a **Agência para depósito**. O robô preenche esse campo e clica no **Confirmar da própria janela**, aguardando sua habilitação pelo site.

A agência se aplica a todas as transferências da minuta, conforme a janela nativa. Os demais dados já preenchidos pelo site permanecem como estão. Após a confirmação, aguarda a janela fechar e o botão **Protocolar** ficar ativo. Quando a confirmação já salvou a minuta, segue diretamente para Protocolar, sem novo clique em Salvar. Depois: Confirmar protocolo → Gerar Recibo → salvar e validar PDF com o número do processo.

O resultado continua: **Valor transferido | Recibo Salvo | Pendente de conferência**. Aprovar Protocolo permanece reservado à etapa humana posterior. Excesso continua somente resultado e não abre a janela de depósito.

A confirmação do depósito é registrada antes do clique e vinculada à ordem no diário; resposta incerta não é repetida. A retomada do rascunho confere processo/protocolo, assinatura, instituições e valores, usando a confirmação anterior da agência quando a página seguinte não a exibe. Resumo/campo com valor divergente impede continuar.

Cadastro de juízes, correção de protocolizado por, desbloqueios, cores, textos e pastas foram preservados. Atualize a **pasta completa da 1.3.55**; sua lista e diário permanecem nos mesmos locais. Foram aprovados 39 cenários direcionados com páginas fictícias. A etapa de transferência ainda aguarda validação do usuário no Sisbajud real. Detalhes em [docs/VALIDACAO_1_3_55.md](docs/VALIDACAO_1_3_55.md).

As seções seguintes registram as versões anteriores. Referências anteriores a conta judicial 1897 correspondem ao campo de agência identificado nesta revisão.

## Correção da leitura do juiz — versão 1.3.54

O cadastro estava correto. O Sisbajud exibia o nome seguido de **(protocolizado por ...)**; o filtro anterior removia apenas **(protocolado por ...)**. Isso fazia o leitor rejeitar o nome correto no texto da ordem e recorrer ao OCR, cuja leitura estava incompleta nos diagnósticos enviados.

O filtro agora aceita as duas grafias, inclusive protocolizada/protocolada, remove a identificação do servidor e confirma o nome com o cadastro local. Acentos, espaços e NBSP continuam normalizados. Não troca letras para adivinhar um juiz.

O OCR permanece como alternativa. Recortes sobrepostos são reconhecidos separadamente para impedir que a limpeza de um recorte apague o nome do seguinte. Se o recorte do cartão não resolver, tenta também a faixa superior de 600 pixels usada na leitura anterior. Nomes conflitantes continuam gerando pendência.

Foram reproduzidas localmente **cinco estruturas HTML enviadas pelo usuário**: a versão anterior rejeitava o nome nas cinco; a correção identificou os três juízes presentes, nas cinco páginas, sem chamar o OCR. Nenhum documento de processo ou diagnóstico privado foi incluído no repositório. **20 testes direcionados aprovados**, incluindo fluxo sintético de desbloqueio e transferência com o formato protocolizado por.

Atualize a **pasta completa da 1.3.54**. A lista de juízes salva em Configurações e o diário de ordens anteriores permanecem nos mesmos locais. Transferência, desbloqueio, cores e textos continuam como na 1.3.53. A reprodução local não emitiu ordens nem acessou a sessão real do Sisbajud. Detalhes em [docs/VALIDACAO_1_3_54.md](docs/VALIDACAO_1_3_54.md).

As seções seguintes registram as versões anteriores.

## Desdobramento integrado — versão 1.3.53

### Cadastro de juízes

Em **Configurações**, ou no botão **Juízes** do desdobramento, adicione/exclua nomes completos e clique em **Salvar lista**. Os seis nomes informados pelo usuário são o cadastro inicial. A lista fica em `%LOCALAPPDATA%/RoboSisbajudDesdobramentoSemTransferencia/juizes.json`, fora da pasta do programa, e sobrevive às atualizações. Cancelar não altera a lista. Duplicatas por acento/espaçamento são rejeitadas; cadastro inválido não é sobrescrito automaticamente.

O juiz precisa ser encontrado na própria ordem e corresponder a um nome cadastrado. Usa o texto do campo nos dados da ordem quando acessível, com OCR local como alternativa; exclui a identificação do protocolador. Seleciona a sugestão oficial correspondente no Sisbajud antes das ações bancárias. Sem correspondência única, registra pendência e segue o lote.

### Funções

- **Resultado:** consulta, classifica e salva o PDF do resultado, sem operação financeira. Preserva a consulta de múltiplos executados do motor aprovado.
- **Desbloqueio:** total do cabeçalho positivo e abaixo de R$150. Seleciona Desbloquear valor em todas as contas verdes, ignora as cinzas, salva/protocola/confirma e salva o recibo. Com a operação selecionada, não exporta antes o resultado original.
- **Transferência:** total a partir de R$150 e abaixo da dívida (parcial), ou exatamente igual à dívida (integral). Seleciona Transferir valor nas contas verdes e confirma a conta judicial **1897** antes do protocolo. Conta ausente/divergente, dívida não comprovada ou controles não reconhecidos geram pendência. Não seleciona a opção de transferir e desbloquear saldo remanescente.
- **Integral com excesso:** total acima da dívida. Salva somente o resultado; não transfere. Negativos também sempre seguem apenas para PDF.

Na combinação Resultado/Desbloqueio/Transferência, cada ordem segue o caminho aplicável. Somente as funções marcadas podem preparar operações. Ordens já encaminhadas podem ter o recibo recuperado sem reenvio. Aprovar Protocolo permanece reservado ao humano, em etapa posterior.

### Textos e cores

A coluna **Observação** preserva as classificações. A coluna **Resultado** usa:

| Situação | Resultado |
|---|---|
| Negativo | Resultado Salvo |
| Irrisório sem desbloqueio | Resultado Salvo \| Sem Desbloqueio |
| Parcial/integral sem transferência | Resultado Salvo \| Sem Transferência |
| Desbloqueio e recibo validado | Valor desbloqueado \| Recibo Salvo \| Pendente de conferência |
| Transferência e recibo validado | Valor transferido \| Recibo Salvo \| Pendente de conferência |
| Excesso | Valor excedente \| Resultado Salvo \| Pendente de conferência |
| Recibo recuperado de ordem anterior | Recibo Salvo \| Pendente de conferência |

Uma ordem não recebe contagem 0/1 ou 1/1. Duas ou mais recebem Concluído X/Y; encaminhamento com recibo validado conta como tarefa do robô concluída, mesmo aguardando conferência/aprovação humana. Estados no diário continuam preservando essa pendência. Detalhes completos ficam no histórico, diagnóstico local e aba Ordens; a tabela mostra pendências curtas sem afirmar salvamento não realizado.

Fundos na Observação, tanto na tela quanto no Excel: **negativo vermelho; irrisório laranja; parcial amarelo; integral verde; excesso azul**. Para resultados combinados prevalece excesso > integral > parcial > irrisório > negativo. A cor continua ligada à classificação após desbloquear/transferir.

O lote continua após ocorrências locais, recuperando a consulta. Parada do operador, sessão/navegador irrecuperável e diário inconsistente/não gravável interrompem a execução. Tentativas de envio com resposta incerta nunca são reenviadas automaticamente. Atualize a **pasta completa da 1.3.53**; nenhuma dependência nova.

70 cenários distintos e uma verificação da interface Windows emulada, com dados fictícios. **Validação no Sisbajud real permanece pendente**, especialmente o formato da etapa da conta judicial. Não foi emitida ordem real. Consulte [docs/VALIDACAO_1_3_53.md](docs/VALIDACAO_1_3_53.md). As seções abaixo são histórico de versões anteriores; esta seção descreve o comportamento atual.

## Juiz da própria ordem, sem lista prévia (1.3.52)

Não é necessário cadastrar nem atualizar uma lista de juízes. O robô lê o nome completo no campo **Juiz Solicitante** dos dados da própria ordem. Quando o texto não está acessível, tenta OCR local do mesmo campo. Exclui a identificação entre parênteses de quem protocolou; não usa o nome do operador.

Antes de preparar as contas, escreve o nome e seleciona a sugestão oficial correspondente no Sisbajud. A comparação admite acentos, espaços e apóstrofos, incluindo MARCO ANTÔNIO/MARCO ANTONIO. Não substitui letras para adivinhar um nome. Se a leitura ou a sugestão não for inequívoca, registra a ocorrência e segue o lote após recuperar a consulta.

O valor e a classificação já lidos continuam registrados na planilha mesmo quando a leitura do juiz falha. A retomada de uma preparação ainda sem salvamento pode revalidar os campos ativos. Diários anteriores continuam compatíveis; confirmações de resultado incerto não são repetidas.

O critério permanece o total do cabeçalho positivo e menor que R$150, com desbloqueio das contas verdes. Após encaminhar e salvar/validar o recibo: **Valor desbloqueado | Recibo Salvo | Pendente de conferência**. **Aprovar Protocolo permanece uma ação humana.**

**Atualização:** use a pasta completa da 1.3.52. Nenhuma dependência nova. 53 cenários distintos aprovados em simulação; validação no Sisbajud real ainda pendente. Detalhes em [docs/VALIDACAO_1_3_52.md](docs/VALIDACAO_1_3_52.md). As seções abaixo documentam versões anteriores; esta seção descreve o comportamento atual da leitura do juiz.

## Desbloqueio — lote contínuo e conferência (1.3.51)

Depois de confirmar o encaminhamento e salvar/validar o PDF, a coluna Observação recebe exatamente:

**Valor desbloqueado | Recibo Salvo | Pendente de conferência**

Uma falha local de consulta, campo, OCR, preparação ou PDF é registrada na ordem/processo e o robô tenta recuperar a consulta para seguir. Ausência de Aprovar Protocolo fica registrada como pendência, com recibo salvo, e não interrompe os demais processos. Esse botão permanece reservado ao humano; o robô não o aciona. O texto da observação é o rótulo operacional solicitado pelo usuário, não uma confirmação da aprovação final no Sisbajud.

O lote só interrompe por parada do operador ou por condição que impeça a continuidade segura, como navegador/sessão não recuperável ou diário inconsistente/não gravável. Diagnósticos das ocorrências ficam em `ocorrencias/<protocolo>/_diagnostico_juiz/` na pasta da execução.

### Rascunhos e ordens existentes

RASCUNHO_SALVO passa a ser reavaliado na página específica da ordem. Com campos editáveis ativos, revalida identidade, total, juiz e instituições antes de preparar. Com apenas Protocolar ativo, pode retomar o rascunho existente sem clicar Salvar novamente, desde que o registro, total, juiz, instituições e resumo de desbloqueio sejam confirmados e não haja operação de transferência. Divergências viram ocorrência para conferência; não se apaga o diário para forçar um novo desdobramento.

Se a ordem já apresentar Gerar Recibo, busca somente o PDF. A situação Não enviada também é aberta para conferir os comandos atuais, em vez de ser ignorada apenas pelo texto da situação. Sem registro confiável ou sem dados/comandos suficientes, anota pendência. Tentativa anterior de confirmação com resultado incerto não é repetida; pode apenas recuperar recibo se o site já o disponibilizar.

Recibos já validados são copiados para a pasta da execução atual sem reenviar protocolo. A observação de sucesso só aparece após validação do PDF; erros de recibo e rascunhos pendentes não recebem Recibo Salvo.

**Atualização:** use a pasta completa da 1.3.51. Nenhuma dependência nova. Validação com cenários simulados; confirmar na página real. Detalhes: [docs/VALIDACAO_1_3_51.md](docs/VALIDACAO_1_3_51.md).

## Desbloqueio — continuar após rascunho salvo (1.3.50)

Uma ordem com **RASCUNHO_SALVO** no diário agora fica **Aguardando**, com motivo explícito, e o lote continua para as demais ordens e processos. Não chama novamente Salvar/Protocolar/Confirmar nessa ordem, não apaga o registro e não cria desdobramento duplicado. A regra também funciona se a consulta mostrar a situação Não enviada.

A ordem preservada não é marcada como concluída e não recebe um recibo fictício. Se houver outra ordem elegível no mesmo processo, ela continua com sua própria sequência de PDF (por exemplo, processo (1).pdf). O relatório final informa as pendências.

A mudança vale para rascunho com salvamento confirmado. Outros estados de etapa incerta continuam exigindo conferência antes de reenviar. OCR, seis juízes, campo Ação, confirmação pelo botão habilitado e aprovação final humana permanecem como antes.

**Atualização:** use a pasta completa da 1.3.50, mantendo seus dados de execução. Nenhuma biblioteca nova. Testes simulados aprovados; validar no Sisbajud real. Detalhes: [docs/VALIDACAO_1_3_50.md](docs/VALIDACAO_1_3_50.md).

## Desbloqueio — Confirmar sem acessar senha (1.3.49)

Remove a verificação do conteúdo do campo de senha na janela Protocolar. O robô não lê, preenche nem valida esse campo: utiliza o botão **Confirmar** quando o próprio Sisbajud o habilita. Se o botão continuar desabilitado durante dez segundos, interrompe sem enviar clique de confirmação. Não contorna autenticação ou desabilitação do site.

Mantém a confirmação da página/identidade após o envio e a etapa **Aprovar Protocolo** reservada ao escrevente. Recibo, limite irrisório, OCR, contas verdes e diário de prevenção de reenvio permanecem como antes.

O histórico recebido mostrou que a ordem foi salva antes da falha de leitura da senha. Rascunhos já registrados como RASCUNHO_SALVO continuam protegidos: esta correção não apaga o diário nem refaz automaticamente esses desdobramentos. A confirmação do rascunho existente pode ser concluída na janela já aberta do Sisbajud, sem criar outra ordem.

**Atualização:** use a pasta completa da 1.3.49. Nenhuma biblioteca nova. Testes simulados aprovados; validar na página real. Detalhes: [docs/VALIDACAO_1_3_49.md](docs/VALIDACAO_1_3_49.md).

## Desbloqueio — encaminhar para aprovação final (1.3.48)

No integrado, **Desbloqueio** identifica o total irrisório, lê o juiz por OCR, prepara todas as contas verdes, salva e encaminha o protocolo para a etapa separada de aprovação humana no Sisbajud. A janela intermediária de revisão por ordem deixa de ser chamada. O robô **não clica em Aprovar Protocolo**; essa etapa final permanece com o escrevente após conferência.

Depois do encaminhamento, verifica a presença de **Aprovar Protocolo** e gera o recibo em PDF com o número do processo. As ordens ficam como **Aguardando**, com indicação de aprovação humana pendente. PDFs de ordens distintas do mesmo processo continuam separados por sufixo.

Se Aprovar Protocolo não aparecer, ainda tenta **Gerar Recibo** e salvar o PDF, conforme solicitado. Após preservar o recibo, registra a etapa não identificada e interrompe o lote antes de novos protocolos para conferência. Não presume aprovação nem reenvia a ordem.

O diário diferencia preparação, protocolo solicitado, aprovação pendente e recibo salvo. Retomadas buscam somente recibos de ordens registradas; etapas incertas bloqueiam reenvio. O modo legado do motor mantém a revisão intermediária quando o encaminhamento para aprovação não é selecionado. Resultado, Transferência, relacionamentos e rotinas SAJ permanecem como antes.

**Atualização:** use a pasta completa da 1.3.48, incluindo `integracao_desdobramento.py`. Nenhuma biblioteca nova. Testes com ambiente simulado; validar o fluxo real de aprovação do Sisbajud no perfil do usuário. Detalhes: [docs/VALIDACAO_1_3_48.md](docs/VALIDACAO_1_3_48.md).

## Desbloqueio — campo Ação (1.3.47)

Adapta a localização do campo **Ação** para controles Material com role listbox, mat-select sem rótulo acessível e select nativo. A busca permanece dentro do próprio painel da conta verde revisada. Se o rótulo Ação não estiver associado ao controle, aceita somente um host compatível no painel, sem duplicar elementos aninhados e sem escolher o primeiro por posição. Dois candidatos, controle rotulado para outra finalidade ou seleção em painel filho impedem o envio.

A conferência final das ações inclui também controles Material legados sem nome acessível. A opção selecionada continua sendo exatamente **Desbloquear valor**, sem transferência. OCR, seis juízes, identificação do verde, total superior, revisão humana e diário/recibo permanecem como antes.

**Atualização:** use a pasta completa. O histórico anterior confirmou total R$ 1,30 e falha em Ação antes de chegar ao OCR. Esta revisão trata o seletor do controle; ainda precisa de validação na página real. Detalhes: [docs/VALIDACAO_1_3_47.md](docs/VALIDACAO_1_3_47.md).

## Desbloqueio — detecção do verde e histórico (1.3.46)

Corrige dois defeitos concretos: o detector desconsiderava verde com transparência baixa e fundo aplicado em tbody/table/contêiner; e um plano sem contas detectadas era marcado como concluído. Agora calcula a cor exibida pelas camadas CSS de cada célula, respeitando fundo cinza opaco sobre verde. O fundo da linha escondido por células opacas não é usado como evidência de conta verde.

O histórico informa o total superior lido, a classificação e quantas contas verdes foram localizadas. Com total irrisório positivo e nenhuma conta detectada, **para na ordem**, registra erro e salva diagnóstico local em `_diagnostico_juiz`. Não trata uma falha de detecção como ausência de bloqueio nem como desbloqueio concluído. Também explicita ordens fora da faixa, situação ainda não Respondida e retomada apenas de recibo de ordem já registrada.

O critério permanece exclusivamente pelo total superior, maior que zero e menor que R$ 150. Parciais e integrais ficam fora do desbloqueio automático. OCR com seis nomes, revisão humana, seleção Ação/Desbloquear valor, diário e recibo permanecem como antes.

**Atualização:** use a pasta completa da versão. Testes com páginas simuladas; a causa exata na página real ainda precisa ser confirmada pelo histórico/diagnóstico. Detalhes: [docs/VALIDACAO_1_3_46.md](docs/VALIDACAO_1_3_46.md).

## Desbloqueio — OCR local e seis juízes (1.3.45)

A identificação do juiz passa a usar **OCR local do Windows**, com os seis nomes fornecidos pelo usuário em `desdobramento_sem_transferencia/ocr_juiz.py`. Lê a imagem da faixa superior da página de desdobramento, compara com a lista e utiliza o nome completo cadastrado. Não depende da extração DOM do texto do juiz. A leitura precisa corresponder a um único nome; ausência, erro de letras ou dois nomes impedem a preparação/envio. Acentos, caixa, apóstrofos e quebras de linha são normalizados, sem escolher o nome mais parecido.

Captura temporária, processada localmente pelo OCR já utilizado no projeto. Recortes sobrepostos permitem ampliar texto em telas largas. Campos editáveis e menus de sugestão são mascarados para não reler o preenchimento do robô. Não captura janela com senha visível; restaura a rolagem e reutiliza resultado apenas quando a imagem mascarada é idêntica. Não envia imagens a serviços externos.

Continua: revisão humana por ordem → preencher/confirmar juiz → Ação/Desbloquear valor em cada conta verde → Salvar → Protocolar → Confirmar → Gerar Recibo. O total superior deve ser positivo e menor que R$ 150; contas cinzas, valores do site, diário e PDFs permanecem como antes.

O histórico identifica **Motor de desbloqueio 1.3.45 | OCR local com seis juízes** e o caminho do módulo efetivamente carregado. Falhas do juiz geram arquivos locais em `_diagnostico_juiz` na pasta da execução; não são enviados automaticamente.

**Atualização:** use a pasta completa da versão. Não substitua apenas o arquivo principal: esta revisão acrescenta `ocr_juiz.py` e `diagnostico_juiz.py`. Nenhuma biblioteca nova; requer OCR disponível nos idiomas instalados no Windows. Os testes automatizados usam resposta OCR simulada; ainda é necessário validar o reconhecimento no Windows e Sisbajud reais. Veja [docs/VALIDACAO_1_3_45.md](docs/VALIDACAO_1_3_45.md).

## Desbloqueio — juiz pela tabela verde (1.3.44)

Prioriza a coluna **Juiz Solicitante** da última resposta bancária nas contas verdes. A coluna é localizada pelo título, sem posição fixa. Remove “protocolado por” e o nome do assessor, incluindo quebras de linha. Se não houver essa coluna nas tabelas verdes, mantém a leitura alternativa no cabeçalho. Juízes divergentes nas contas verdes ou célula de juiz ilegível interrompem o fluxo, sem substituir por um nome presumido.

A sequência passa a ser: identificar o juiz → revisão humana da ordem → preencher e confirmar a sugestão do juiz → rolar até o campo **Ação** abaixo de cada conta verde → selecionar **Desbloquear valor** → Salvar → Protocolar → Confirmar → Gerar Recibo. O histórico informa o juiz encontrado, a quantidade de contas verdes e cada seleção de Ação. Contas cinzas continuam ignoradas; o critério permanece pelo total superior positivo e menor que R$ 150, sem soma de saldos individuais.

Mantém os valores preenchidos pelo site, a revisão por ordem, o diário contra reenvio e o recibo PDF. Testes com páginas simuladas; esta revisão ainda precisa ser validada no Sisbajud real. Detalhes: [docs/VALIDACAO_1_3_44.md](docs/VALIDACAO_1_3_44.md).

**Atualização a partir da 1.3.43:** feche o programa e substitua `robosisbajud_integrado_5func_v1.PY` e `desdobramento_sem_transferencia/desbloqueio.py`, ou use o pacote completo. Nenhuma biblioteca nova.

## Desbloqueio — juiz e contas verdes (1.3.43)

A leitura do juiz ganhou uma alternativa pelo texto renderizado de **Dados da Ordem Judicial**, inclusive quando os metadados usam tabelas ou tags diferentes. Mantém somente o nome completo, sem “protocolado por” e assessor. Após escrever o nome, aguarda a sugestão do Sisbajud e clica na opção de nome exato; usa Enter como alternativa se não aparecer uma opção acessível.

A rotina deixou de expandir indiscriminadamente os painéis. Contas cinzas são ignoradas; contas verdes identificadas são abertas e preparadas uma a uma. Se o conteúdo de um painel recolhido não estiver disponível para identificar sua cor, a execução pede conferência manual em vez de presumir que não há bloqueio ou abrir uma conta desconhecida.

Continuam o critério pelo total superior (maior que zero e menor que R$ 150), os valores preenchidos pelo site, a revisão humana por ordem, o diário contra reenvio e o recibo PDF. A atualização foi verificada com páginas simuladas; ainda precisa ser conferida no Sisbajud real. Veja [docs/VALIDACAO_1_3_43.md](docs/VALIDACAO_1_3_43.md).

**Atualização a partir da 1.3.42:** feche o programa e substitua `robosisbajud_integrado_5func_v1.PY` e `desdobramento_sem_transferencia/desbloqueio.py`, ou use o pacote completo. Nenhuma biblioteca nova.

## Desbloqueio — confirmação do juiz com Enter (1.3.42)

Após selecionar **Desbloquear valor** em todas as contas verdes, uma a uma e rolando a página, preenche somente o nome completo do juiz do cabeçalho e confirma com **Enter**. Em seguida mantém Salvar → Protocolar → Confirmar → Gerar Recibo. A seleção de todas as contas verdes já existia; o ajuste desta versão é a confirmação do juiz.

O critério é o total superior positivo e menor que R$ 150, sem somar ou classificar saldos de cada conta. Preserva os valores preenchidos pelo site. O PDF do recibo é obtido diretamente, sem Ctrl+S, na pasta escolhida, com número do processo e sufixos para ordens distintas. A revisão humana por ordem e o diário contra reenvio continuam ativos.

Para atualizar a partir da 1.3.41, feche o programa e substitua `robosisbajud_integrado_5func_v1.PY` e `desdobramento_sem_transferencia/desbloqueio.py`, ou use o pacote completo. Nenhuma dependência nova. Validação local: [docs/VALIDACAO_1_3_42.md](docs/VALIDACAO_1_3_42.md). A execução real desta revisão ainda precisa ser validada pelo usuário.

## Desbloqueio — correção da leitura do juiz no cabeçalho

Corrige a extração do nome do juiz, que podia falhar ou se confundir com o campo editável, a coluna das tabelas e outros rótulos da página. A leitura agora prioriza os metadados da ordem e aceita nome em texto solto após BR, em spans ou no mesmo DIV do rótulo. Remove “protocolado por” e o nome do assessor. Campos editáveis e tabelas bancárias são excluídos; um candidato colateral inválido não invalida o nome correto do cabeçalho. Nomes divergentes continuam impedindo o envio.

**Atualização a partir da 1.3.40:** feche o programa e substitua `robosisbajud_integrado_5func_v1.PY` e `desdobramento_sem_transferencia/desbloqueio.py`. Também é possível copiar a pasta completa desta versão, preservando imagens e calibrações. Nenhuma biblioteca nova é necessária.

O critério continua exclusivamente pelo total do cabeçalho, positivo e menor que R$ 150. A revisão humana por ordem, o preenchimento do juiz sem assessor, o diário contra reenvio e o recibo foram preservados. A correção foi verificada em 12 cenários de leitura do nome e dois fluxos completos simulados, incluindo retomada de recibo sem repetir protocolo. Ainda precisa ser conferida na página real do usuário. Detalhes em [docs/VALIDACAO_1_3_41.md](docs/VALIDACAO_1_3_41.md).

## Histórico — 1.3.40 — Desbloqueio de irrisórios


A subopção **Desbloqueio** está disponível para teste. A elegibilidade usa exclusivamente o **valor bloqueado do cabeçalho**, como solicitado pelo usuário: maior que zero e menor que R$ 150,00. Não soma nem classifica valores conta a conta. Nas ordens elegíveis, localiza todas as instituições com bloqueio destacado em verde, abre os painéis necessários e seleciona exatamente **Desbloquear valor** em Ação. Mantém o valor preenchido automaticamente pelo Sisbajud.

**Uso:** selecione Desbloqueio, confira a planilha de processos, informe o período e escolha a pasta dos recibos. Faça login no navegador do robô e verifique a aba de Ordens Judiciais. Inicie o lote. O pai Desdobrar ordem continua ativando somente Resultado; o desbloqueio exige marcar explicitamente sua própria subopção. Transferência continua indisponível.

**Revisão humana por ordem:** antes de salvar e enviar, a interface mostra processo, protocolo, total do cabeçalho, instituições/executados e nome do juiz. O operador pode **Aprovar e protocolar esta ordem**, **Pular esta ordem** ou **Parar lote**. Não há aprovação global do lote. Dados alterados durante a revisão exigem nova conferência; a aprovação não vale para outra ordem. Essa revisão acompanha a emissão de ordem judicial que libera valores.

Após a aprovação individual, o robô seleciona Desbloquear valor nas instituições verdes, preenche Juiz Solicitante com somente o nome completo extraído do cabeçalho (sem “protocolado por”), clica em Salvar e Protocolar e confirma a janela do site se a senha já estiver preenchida. A senha permanece no navegador: não é extraída, armazenada ou registrada em log. Se não estiver preenchida, a rotina para para conferência do rascunho, sem confirmar o protocolo.

Em seguida, aguarda a página de detalhamento com Gerar Recibo, abre o PDF, confere seu tipo/ação, processo e protocolo e salva **`processo.pdf`**, **`processo (1).pdf`** etc. As ações bancárias são selecionadas em seus próprios painéis, com rolagem até as instituições fora da área visível. Valores zero ou iguais/superiores a R$ 150 não são desbloqueados. Se houver mais de um total de cabeçalho na mesma ordem, a primeira versão pede conferência manual, sem somar os executados nem enviar o desbloqueio.

**PDFs:** somente Desbloqueio não aciona Exportar PDF do resultado. Se Resultado também estiver marcado, os PDFs da consulta ficam em `resultados/` e os recibos na raiz da execução, preservando os nomes por processo e ordem. O Excel de acompanhamento continua sendo salvo. O formato do recibo real ainda precisa ser validado no teste do usuário; se não for reconhecido, é preservado para diagnóstico e a ordem não é reenviada.

**Retomada:** um diário persistente em `%LOCALAPPDATA%/RoboSisbajudDesbloqueio/` registra a revisão, a solicitação de salvamento, o rascunho, a solicitação de protocolo, o protocolo confirmado e o recibo salvo. Há trava de execução no mesmo perfil. Se o protocolo foi confirmado e só faltou o recibo, a retomada abre o documento sem repetir a ordem. Se houve interrupção numa etapa cujo efeito não foi confirmado, a rotina bloqueia o reenvio e pede conferência no Sisbajud. O diário é separado da pasta de saída para preservar esse controle entre execuções.

**Atualização a partir da 1.3.39:** com o programa fechado, substitua `robosisbajud_integrado_5func_v1.PY`, `integracao_desdobramento.py` e copie a pasta completa `desdobramento_sem_transferencia/`. Mantenha os demais módulos, imagens e calibrações. Abra pelo mesmo iniciador. Não há novas dependências. O avulso de Resultado permanece disponível; o novo Desbloqueio é acessado pela interface integrada.

Verificação: 15 cenários de motor com Chromium e páginas simuladas, dois testes de serviço com CDP real e quatro scripts gráficos no Windows emulado passaram. Cobrem total do cabeçalho sem soma por instituição, todas as instituições verdes, limiares, revisão obrigatória, juiz, dados alterados, senha ausente, dois protocolos/recibos, retomada de recibo e prevenção de reenvio após resposta incerta. As rotinas existentes foram preservadas. **Esta é a primeira versão de Desbloqueio e aguarda teste no Sisbajud real.** Veja [docs/VALIDACAO_1_3_40.md](docs/VALIDACAO_1_3_40.md).

## Histórico — 1.3.39 — Subopções de Desdobrar ordem


A função **Rotina Sisbajud → Desdobrar ordem** agora possui três subopções internas, no mesmo padrão visual das subopções SAJ:

- **Resultado:** executa a consulta já implementada e validada, com classificação e PDFs por ordem.
- **Transferência:** visível e desabilitada, aguardando desenvolvimento conjunto. Está prevista para resultados PARCIAL e INTEGRAL sem excesso.
- **Desbloqueio:** visível e desabilitada, aguardando desenvolvimento conjunto. Está previsto para resultados IRRISÓRIO.

Marcar Desdobrar ordem ou sua filha Resultado ativa o mesmo robô existente. A marcação fica sincronizada; desmarcar Resultado desliga esse modo. As opções futuras não são executadas nem selecionadas pelo pai. A consulta atual conserva período obrigatório, classificações, múltiplas ordens, PDFs individuais e retomadas. O título do painel passa a **Desdobrar ordem · Resultado**.

A ordem Sisbajud/SAJ, cores, ícones, fonte e disposição foram mantidas. A lateral continua acessível por rolagem em janelas menores. O relacionamento conserva pausa fixa de 5 segundos e tentativas ilimitadas no mesmo processo.

**Atualização a partir da 1.3.38:** feche o programa e substitua `robosisbajud_integrado_5func_v1.PY` e `integracao_desdobramento.py`. Mantenha os demais arquivos, imagens e calibrações. Abra pelo mesmo iniciador. Não há novas dependências.

Verificação: cinco scripts gráficos passaram no Windows emulado, cobrindo opções disponíveis e futuras, seleção pelo pai e pela filha, bloqueio durante execução, troca de rotinas, consulta simulada com retomadas, aparência e rolagem em três tamanhos. Os motores foram preservados byte a byte. A mudança de interface aguarda validação do usuário. Veja [docs/VALIDACAO_1_3_39.md](docs/VALIDACAO_1_3_39.md).

## Histórico — 1.3.38 — Verificar relacionamento com pausa fixa


Por solicitação do usuário, cada nova tentativa após aviso, excesso de requisições ou ausência de resposta usa uma **pausa fixa de 5 segundos**. Não há aumento progressivo nem limite automático de tentativas: a consulta permanece no mesmo processo/documento até obter a resposta de relacionamento do Sisbajud ou o operador clicar em **Parar**.

O robô continua fechando avisos e reconstruindo uma minuta vazia antes da nova consulta. Um aviso não é resultado negativo. COM RELACIONAMENTO exige quantidade positiva; SEM RELACIONAMENTO exige zero e certidão correspondente salva e validada. O rodapé informa a espera e Parar funciona durante a pausa. As conferências de documento, sessão e recuperação da pesquisa permanecem.

**Atualizar a 1.3.37:** com o programa fechado, substitua o arquivo principal `robosisbajud_integrado_5func_v1.PY` e copie a pasta `relacionamento_bancario/` desta versão. Abra pelo mesmo iniciador. Não há novas bibliotecas nem recalibração. O avulso de relacionamento passa a 0.1.2 com a mesma pausa fixa.

Dez testes focados passaram: avisos repetidos, mensagens variadas antes da certidão, excesso de requisições, resposta inválida, recuperação temporária, interrupção manual e conferência de 5 segundos em todas as tentativas. As funções SAJ e de desdobramento foram preservadas. A 1.3.37 foi validada pelo usuário; a alteração de intervalo da 1.3.38 aguarda seu teste. Detalhes em [docs/VALIDACAO_1_3_38.md](docs/VALIDACAO_1_3_38.md).

## Histórico — 1.3.37 — Verificar relacionamento validado


A consulta de relacionamento agora fecha avisos do Sisbajud e repete a consulta do **mesmo CPF/CNPJ e processo** enquanto o site não retornar a quantidade de relacionamentos. Excesso de requisições, mensagens de cadastro/RFB, indisponibilidade temporária, alertas do navegador e ausência de resposta não são convertidos em SEM RELACIONAMENTO nem fazem a rotina pular para o próximo processo.

**Como funciona:** o robô dispensa botões inequívocos de aviso (OK, FECHAR, Entendi ou Close), aguarda e abre nova minuta vazia para pesquisar o mesmo documento novamente. A espera por excesso de requisições aumenta de 10 para 20, 40 e até 60 segundos; se o aviso informar um intervalo maior, esse intervalo é respeitado. Outros avisos usam pausas de 3, 6, 12, 24 e até 30 segundos. As consultas continuam na mesma sessão autorizada; não há troca de identidade, paralelização ou envio acelerado de requisições.

Não há limite automático de tentativas para esses avisos. O rodapé e o Histórico mostram o processo, a tentativa e a espera. **Parar** permanece disponível, inclusive durante uma pausa longa; o processo fica pendente de conclusão e pode ser retomado. Login expirado, saída da rotina ou reconstrução de pesquisa com dados não confirmados interrompem a execução para conferência. Documentos inválidos/truncados, PDFs incorretos e falhas técnicas continuam sem gerar resultado negativo.

O resultado só é confirmado pela quantidade numérica retornada pelo site: maior que zero gera COM RELACIONAMENTO; zero exige certidão correspondente ao documento, salva e validada antes de concluir SEM RELACIONAMENTO. Se uma pergunta não tiver botão seguro de fechamento, a pesquisa é reconstruída sem aceitar Sim ou ações de ordem.

**Atualizar a 1.3.36:** com o programa fechado, substitua `robosisbajud_integrado_5func_v1.PY`, `integracao_relacionamento.py` e copie a pasta `relacionamento_bancario/` desta versão. Mantenha os demais módulos, imagens e calibrações. Nenhuma nova biblioteca é necessária. Abra pelo mesmo `iniciar.bat`. O avulso de relacionamento 0.1.1 recebe o mesmo tratamento.

Verificação: 26 testes de regras, PDFs, navegador e retentativas passaram, além de quatro scripts gráficos no Windows emulado, incluindo o botão Parar durante espera, consulta integrada, aparência e regressão do desdobramento. O teste do aviso azul sem resposta aguardou o prazo real de resposta; as pausas entre tentativas foram encurtadas apenas nos testes e seus valores reais foram conferidos. A atualização aguarda validação do usuário no Sisbajud. Detalhes em [docs/VALIDACAO_1_3_37.md](docs/VALIDACAO_1_3_37.md).

A versão 1.3.36 foi aprovada pelo usuário e permanece como referência anterior estável.

## Histórico — Desdobrar ordem integrado na 1.3.36 (aprovada)


A função **Rotina Sisbajud → Desdobrar ordem** agora executa o motor **0.1.7 aprovado pelo usuário**. O painel segue o visual das demais rotinas, com conexão ao navegador, datas inicial/final, cartões de andamento, seleção múltipla e tabela **Processo / Observação / Resultado**. A Rotina Sisbajud permanece acima da SAJ e os títulos continuam sem contagens.

**Atualização a partir da 1.3.35:** feche o programa e substitua o arquivo `robosisbajud_integrado_5func_v1.PY`, adicione `integracao_desdobramento.py` na pasta principal e copie a pasta completa `desdobramento_sem_transferencia/` desta versão. Mantenha `integracao_relacionamento.py`, `relacionamento_bancario/` e os demais arquivos existentes juntos. Também é possível extrair o pacote completo em outra pasta e copiar suas imagens/calibrações locais. Abra pelo mesmo `iniciar.bat`. Não há bibliotecas novas para quem já usa o relacionamento integrado; se necessário, use o instalador existente.

### Uso

1. Marque **Desdobrar ordem** na Rotina Sisbajud.
2. Escolha a planilha Excel/CSV com uma coluna **Processo** ou **Número do Processo** e a **Pasta de resultados e PDFs**.
3. Clique em **Conferir planilha** e informe **Data inicial** e **Data final** do protocolamento em DD/MM/AAAA.
4. Use **Abrir navegador**, faça login e deixe **Ordens Judiciais** aberta. Clique em **Verificar conexão** e selecione a aba.
5. Clique em **Iniciar lote** ou selecione linhas e use **Executar selecionado**.

A rotina aplica as datas pelos calendários do site, consulta todas as ordens do período e detalha apenas as Respondidas. Antes de cada ordem seguinte faz nova consulta do mesmo processo/período e seleciona pelo protocolo. Salva PDFs originais separados como `processo.pdf`, `processo (1).pdf`, `processo (2).pdf`. Aceita os dois títulos de detalhamento identificados no Sisbajud e confere processo/protocolo antes de salvar. Situações ainda sem resposta, como Consolidando respostas, aparecem literalmente em Resultado.

**Observação** recebe NEGATIVO, IRRISÓRIO, PARCIAL ou INTEGRAL; várias ordens ficam separadas por `/`, por exemplo `NEGATIVO/PARCIAL`. O limite de irrisório permanece abaixo de R$ 150,00. A entrada é preservada. Não há transferência, desbloqueio, salvamento de alterações ou protocolo de ordens.

Cada execução cria uma pasta `Execucao_NNN` com os PDFs, `RESULTADO.xlsx` (três colunas e aba Ordens), entrada consultada e arquivos técnicos. Um PDF rejeitado fica separado em `_diagnostico_pdf/`, sem contar como concluído. Use **Abrir resultados** para acessar a pasta e **Exportar relatório** para salvar outro Excel. Dois cliques numa linha mostram detalhes e caminhos dos PDFs.

**Retomadas:** Retomar lote consulta os pendentes do lote atual; Retomar erros inclui somente falhas. Os resultados concluídos permanecem na sessão, com os PDFs nas respectivas pastas originais. A nova execução guarda o relatório consolidado e os novos PDFs; não copia os PDFs das execuções anteriores. O timer exclui a pausa. Se mudar o período depois de iniciar, use Iniciar lote para refazer a lista com as novas datas. Se trocar a planilha, confira-a novamente antes de executar.

Os modos SAJ, Relacionamento e Desdobramento mantêm listas, resultados e métricas separados ao alternar durante a sessão. O perfil de navegador e as preferências de pasta/período do avulso são reaproveitados. O avulso continua disponível pelo iniciador de sua própria pasta. **Minutar ordem** permanece em preparação; o desdobramento com transferência será tratado posteriormente.

Verificação: 17 testes de regras/PDFs, um teste de serviço com CDP real e site simulado e oito scripts gráficos no Windows emulado passaram. As funções do motor 0.1.7 foram preservadas por comparação AST; os motores SAJ e relacionamento, requisitos, imagens e iniciadores foram preservados. A integração 1.3.36 aguarda validação do usuário no site real. Detalhes em [docs/VALIDACAO_1_3_36.md](docs/VALIDACAO_1_3_36.md).

## Histórico — 1.3.35 — Interface de relacionamento padronizada

Aplica a prévia aprovada pelo usuário: **Rotina Sisbajud acima de Rotina SAJ**, sem as contagens “3 robôs” e “5 funções” nos títulos. O painel de relacionamento usa o mesmo padrão de cores, fontes Segoe UI, ícones de contorno, caixas de seleção, tabela e botões das rotinas SAJ.

Quatro cartões apresentam processos, válidos, com relacionamento e sem relacionamento. Os resultados recebem indicadores azuis (COM RELACIONAMENTO) ou verdes (SEM RELACIONAMENTO); as linhas mantêm cores neutras e seleção azul clara. Os botões de navegador, conexão, exclusão, modelo Excel e resultados têm ícones. O seletor de aba usa fundo branco. A disposição adapta-se à largura da janela e mantém rolagem em janelas menores.

**Atualização a partir da 1.3.34:** com o programa fechado, substitua **`robosisbajud_integrado_5func_v1.PY`** e **`integracao_relacionamento.py`**, mantendo-os juntos na pasta principal. Nenhuma biblioteca nova ou recalibração é necessária. Também é possível baixar o repositório completo, preservando suas imagens e calibrações locais. Abra pelo mesmo `iniciar.bat`.

A consulta, conexão, geração de certidões, planilhas, pastas de execução, retomadas e timer conservam o funcionamento da 1.3.34 validada pelo usuário. Motores SAJ e do relacionamento, imagens, calibrações e arquivos BAT foram preservados. Não há mudança nas regras de classificação nem protocolo de ordens.

Verificação: quatro scripts gráficos passaram no Windows emulado, abrangendo a aparência, seleção, rolagem, troca entre modos, consulta simulada, retomadas, timer e exportação. Comparações AST e hashes confirmaram a preservação dos motores. Detalhes em [docs/VALIDACAO_1_3_35.md](docs/VALIDACAO_1_3_35.md).

O desenho desta interface foi aprovado; a implementação 1.3.35 está disponível para validação em uso. **Última versão funcional aprovada: 1.3.34**, commit `e8b8624bca8545d5e98b63609bb94c3dbf04a0b0`. Confirmação do usuário: “Totalmente funcional! A integração funcionou.”

## Histórico — 1.3.34 — Verificar relacionamento integrado (validada)

A opção **Rotina Sisbajud → Verificar relacionamento** agora executa o motor do avulso 0.1.0 testado pelo usuário. Ao selecioná-la, o painel exibe conexão ao navegador, escolha da aba, tabela Processo/Documento/Relacionamento/Resultado, modelo Excel e acesso aos resultados. A seleção e a lista SAJ são recuperadas ao voltar para Rotina SAJ. Os modos executam separadamente; não há encadeamento automático com juntada ou observação nesta versão.

**Instalação:** baixe e extraia o repositório completo. Execute `instalar_bibliotecas.bat` uma vez para instalar Playwright e pypdf no mesmo Python do programa; abra normalmente por `iniciar.bat`. Preserve suas imagens e arquivos de calibração. Nesta versão não basta substituir apenas o arquivo principal: ele usa `integracao_relacionamento.py` e a pasta `relacionamento_bancario/`.

**Uso:** marque Verificar relacionamento, escolha a planilha com **Processo** e **Documento** (CPF/CNPJ em texto, preservando zeros), selecione a **Pasta de resultados e certidões** e clique em **Conferir planilha**. Use **Abrir navegador**, faça login no Sisbajud e deixe a página **Minutas Pendentes** aberta. Clique em **Verificar conexão**, escolha a aba e inicie o lote. O perfil e a porta do robô avulso são reaproveitados; o navegador permanece aberto ao terminar. Não é necessário instalar outro navegador do Playwright ou calibrar imagens para esta rotina.

**Saídas:** cada execução cria `Execucao_001`, `Execucao_002` etc. O `RESULTADO.xlsx` tem Processo, Documento e Resultado (COM RELACIONAMENTO ou SEM RELACIONAMENTO), mais a aba de detalhes. Quando não há relacionamento, a certidão validada é salva como `número-do-processo.pdf`. A entrada nunca é sobrescrita. Os CSVs técnicos e a entrada consultada ficam na mesma pasta. Clique duas vezes em uma linha para consultar os detalhes.

**Controles:** Iniciar lote, Executar selecionado, Parar, Retomar lote, Retomar erros e Exportar relatório. A seleção admite Ctrl/Shift, caixas por linha e exclusão múltipla da lista. Retomar lote inclui falhas, interrupções e pendentes do lote atual; Retomar erros inclui apenas falhas reais. Sucessos anteriores são reaproveitados pelos históricos técnicos e as certidões são copiadas e validadas na nova pasta. O timer continua sem incluir a pausa. A retomada automática vale durante a sessão do programa, com os arquivos técnicos mantidos nas pastas originais.

As rotinas SAJ e seus motores/calibrações foram preservados. **SEM RELACIONAMENTO → código 938** continua aceito na juntada. Minutar ordem e Desdobrar ordem permanecem em preparação no integrado; o experimental de desdobramento continua avulso. A consulta não protocola ordens e não altera processos no SAJ. Limites do site e recuperação insegura interrompem o lote.

Verificação: 39 scripts de regressão local, 5 scripts de interface no Windows emulado e 17 testes do motor/planilhas/conexão passaram. As consultas de teste usam páginas locais simuladas, sem acesso a processos reais. A integração 1.3.34 foi validada pelo usuário: “Totalmente funcional! A integração funcionou.” Ela passa a ser a referência estável funcional. Veja [docs/VALIDACAO_1_3_34.md](docs/VALIDACAO_1_3_34.md).

## Histórico — versão aprovada e referência estável: 1.3.33

**Aprovada pelo usuário em 09/12/2026:** “Versão aprovada.” Código aprovado: `f07dfb140edeffd397a726b2a262d857d1224c81`.

A 1.3.33 passa a ser a última versão aprovada e a referência para próximas alterações ou restauração, incluindo o menu Funções separado em Rotina SAJ e Rotina Sisbajud, sem numeração. As três opções Sisbajud permanecem preparadas na interface e aguardam integração dos motores. Este registro não altera código, imagens ou calibrações e não exige novo download. As aprovações anteriores abaixo são históricas.

## Interface 1.3.33 — Funções por rotina, sem números (aprovada em 09/12/2026)

Implementa a imagem aprovada pelo usuário: menu **Funções** com duas seções visíveis, **ROTINA SAJ — 5 funções** e **ROTINA SISBAJUD — 3 robôs**. Os números das etapas foram retirados. Os ícones ficam à esquerda e as caixas à direita, com subopções abaixo.

**Rotina SAJ:** Encerrar pendências (Transição de fila), Juntar documento, Retirar sigilo (Petições e Decisão), Liberar peças e Alterar observação. As caixas dos grupos permitem marcar/desmarcar as subopções juntas; a seleção individual de Petições e Decisão continua independente. A opção Todas não implementada fica fora da apresentação aprovada.

**Rotina Sisbajud:** Minutar ordem, Desdobrar ordem e Verificar relacionamento. Nesta entrega, as três opções organizam a interface para receber os motores. Elas ainda não executam automação no integrado: Conferir/Iniciar informa quais opções aguardam integração e bloqueia a execução para não iniciar SAJ por engano. O programa experimental `desdobrar_ordens/` permanece separado.

O visual mantém tabela editável, seleção múltipla, relatórios, retomada, contadores, timer e menu lateral. Inclui os ícones Lucide de documento simples, documento com mais e relacionamento. Estão embutidos no arquivo principal, com a licença existente; nenhuma biblioteca ou imagem de calibração nova é necessária. A lateral utiliza rolagem nas janelas menores.

**Atualização a partir da 1.3.32:** basta substituir `robosisbajud_integrado_5func_v1.PY`. Mantenha os motores e suas imagens/calibrações. O funcionamento de fechamento de Pendências e Prazos validado na 1.3.32 foi preservado.

Verificação: **39 scripts locais e 6 scripts gráficos no Windows emulado passaram**. Comparação AST confirmou 30 funções/classes de motores, leitura de planilha, resultados e métricas idênticas à base 1.3.32. O layout e a implementação foram aprovados pelo usuário no fluxo testado. Detalhes em [docs/VALIDACAO_1_3_33.md](docs/VALIDACAO_1_3_33.md).

## Histórico — versão validada 1.3.32

**Validada pelo usuário em 09/12/2026:** “Versão validada”. Código aprovado: `477d2cbb962fe3e49c20109c595bd0703fcff129`.

A 1.3.32 passa a ser a última versão aprovada e a referência para próximas alterações ou restauração, incluindo o fechamento de Pendências e Prazos pelo clique no título antes de Enter, no fluxo testado pelo usuário. Este registro preserva o código, as imagens e as calibrações. Não exige novo download. As aprovações e verificações anteriores abaixo são históricas.

## Correção 1.3.32 — ativar o título e dar Enter (validada em 09/12/2026)

Aplica a sequência proposta pelo usuário para a janela de pendências durante a juntada com Encerrar pendência desmarcado:

1. Localizar o título **Pendências e Prazos do Processo**.
2. Clicar no título para ativar a janela.
3. Enviar **Enter** uma vez e conferir que o título desapareceu.

Essa tentativa por imagem vem antes da exigência anterior de foco interno/contêiner nativo. Reaproveita `pendencias.png` e `pend_titulo.png`, comparando preferencialmente a parte do texto claro da legenda. Isso permite barras com larguras diferentes sem alterar as imagens originais. Duas legendas distintas visíveis interrompem a ação. A verificação mantém o mesmo processo do SAJ e confirma que a janela ativa corresponde ao elemento clicado antes de Enter.

Quando a legenda só é reconhecida pelo Windows, o recurso nativo também passa a clicar no título antes da conferência de foco. Se o primeiro Enter não fechar, tenta o Fechar já existente sem repetir Enter. Não marca caixas nem executa a função Encerrar pendência. Com essa função marcada, seu motor anterior permanece responsável pela janela.

**Atualização:** substitua juntos `robosisbajud_integrado_5func_v1.PY` e `robo_sisbajud_v9.py`. Preserve o motor de observação da 1.3.30, as imagens e suas calibrações. Não foi criada nova imagem obrigatória nem adicionada biblioteca. Se o texto do título tiver aparência/escala diferente, a calibração existente do título continua sendo o local para ajustar o recorte.

Passaram **39 scripts locais e 3 scripts no Windows emulado**. O teste dedicado criou um painel Win32 que só aceita Enter após receber o clique real na sua legenda, confirmando a ordem dos eventos. A comparação do recorte foi verificada separadamente com a imagem distribuída em uma barra mais estreita. Validada pelo usuário no fluxo testado. Detalhes em [docs/VALIDACAO_1_3_32.md](docs/VALIDACAO_1_3_32.md).

## Correção 1.3.31 — Pendências e Prazos (09/12/2026, aguardando teste do usuário)

Corrige limites do reconhecimento 1.3.30: o título do diálogo pode estar em uma barra interna pequena, em vez de ocupar a janela inteira, e o Enter pode não fechar o modal. O robô passa a identificar o contêiner da barra, confirmar o vínculo com o SAJ ativo e conferir o foco antes de usar Enter. Se necessário, reaproveita a imagem `pendencias` já existente para reconhecer a legenda desenhada.

Se o Enter não fechar, usa somente o botão **Fechar** identificado dentro do diálogo e confirma seu desaparecimento. Se o foco estiver fora do modal ou Confirmar estiver habilitado, vai diretamente ao Fechar confirmado. Não seleciona caixas, não aciona Confirmar e não registra encerramento de pendência. Continua respeitando a opção Encerrar pendência quando ela está selecionada. Aceita as variantes do título com e sem a conjunção “e”.

Atualize **`robosisbajud_integrado_5func_v1.PY` e `robo_sisbajud_v9.py` juntos**. Mantenha o motor de observação da 1.3.30, suas imagens e calibrações. Não há nova dependência nem nova imagem obrigatória. As alterações de Observação e SEM RELACIONAMENTO → 938 foram preservadas.

Verificação: **38 scripts locais e 2 scripts no Windows emulado passaram**. O teste Win32 reproduziu legenda em barra interna de 32 pixels e Enter ignorado, confirmando o acionamento de Fechar sem Confirmar ou caixas. Continua pendente testar no SAJ real. Veja [docs/VALIDACAO_1_3_31.md](docs/VALIDACAO_1_3_31.md).

## Atualização 1.3.30 — 09/12/2026 (aguardando teste do usuário)

- **Juntada sem Encerrar pendência marcado:** além da espera inicial, monitora a janela nativa “Pendências e Prazos (do Processo)” durante a juntada. Envia apenas Enter para dispensá-la e confirma seu fechamento. Não marca caixas nem executa o encerramento de pendências. Com Encerrar pendência selecionado, mantém o motor existente dessa função.
- **Observação:** aceita `Processo` ou `Número do Processo` e `Observação`, com acentos ou sem acentos no cabeçalho. Copia o texto da observação sem modificar espaços, maiúsculas, acentos ou quebras de linha. `Status` permanece aceito como cabeçalho antigo. O robô avulso e o integrado no modo de observação passam a exibir **Observação** na interface.
- **SEM RELACIONAMENTO:** status válido para juntada, associado automaticamente ao código **938**, inclusive ao editar/reconferir a tabela. IRRISÓRIO mantém 938; PARCIAL e INTEGRAL mantêm 939.
- Se a planilha tiver **Status e Observação** e as duas funções estiverem selecionadas, usa Status para o código da juntada e Observação para o texto, sem misturá-los. O relatório combinado inclui as duas informações. Sem juntada, a coluna exibida e exportada é Observação.

Use os mesmos BATs. Atualize o arquivo integrado e os motores `robo_sisbajud_v9.py` e `robo_observacao_v12.py` juntos. Não requer novas bibliotecas, imagens ou recalibração. A pasta experimental `desdobrar_ordens/` não foi modificada. Os históricos e calibrações existentes são preservados.

Verificação: **37 scripts locais e 4 scripts gráficos no Windows emulado passaram**, incluindo um diálogo nativo simulado, edição/exportação de observações e regressão de retomada. A validação no SAJ real do usuário permanece pendente. Detalhes em [docs/VALIDACAO_1_3_30.md](docs/VALIDACAO_1_3_30.md).

## Histórico — aprovação 1.3.29

**Aprovada pelo usuário em 04/12/2026:** “Aprovada a versão 1.3.29”. Código aprovado: `128c1635ff0001fd9b40a3ad57adbe5eedf7a528`. Esta passa a ser a referência estável para próximas alterações e eventual restauração, incluindo a nova interface e os ícones ajustados à referência.

Este registro preserva o código, as imagens, os ícones e as calibrações da versão testada. Não requer novo download. Combinações de funções ainda não testadas continuam sujeitas à validação específica. As notas de aprovação anteriores abaixo são históricas.

## Ajuste visual 1.3.29 — símbolos e ícones de traço da referência

Substitui os desenhos simplificados por ícones de traço padronizado Lucide: robô em Rotina do processo; camadas nas ações de bloqueio/liberação; círculo com confirmação na pendência; documento na juntada e exportação; cadeado com fechadura; balão com três pontos na observação; pastas em Arquivos e Escolher; barras em Relatórios; engrenagem e ajuda; setas de atualização em Retomar lote; e gráfico circular no Status PARCIAL. Mantém as cores e os símbolos da referência enviada como direção visual.

As caixas marcadas passam a usar fundo azul com confirmação branca, preservando as mesmas variáveis e comandos dos Checkbuttons. As caixas da tabela e a seleção múltipla continuam funcionando. Botões Escolher e subopções foram ajustados para acomodar os ícones. A lateral exibe rolagem e aceita a roda do mouse quando necessário em janelas menores.

Os ícones estão embutidos no arquivo principal, com sua licença completa, e não precisam de download nem de um pacote novo na máquina do usuário. A atribuição também está em `LICENCA_ICONES_LUCIDE.txt`. SVGs de origem: https://github.com/lucide-icons/lucide — commit 8e3f283942b76e31d97515695d2cc250db1f2fa4. Os ícones da interface são independentes das imagens calibradas do SAJ, que foram preservadas.

35 testes locais passaram. A interface real em Windows emulado passou com confirmação visual azul/branca, comandos de marcação, seleção simples/Ctrl/Shift, edição, exclusão, navegação, exportação, bloqueio de controles, métricas e layout em 1366/1280/1000 pixels. A comparação por AST confirmou que motores e regras de execução permanecem idênticos à 1.3.28. A revisão visual foi aprovada pelo usuário; a **1.3.29 passa a ser a referência estável mais recente**.

Atualize somente `robosisbajud_integrado_5func_v1.PY`, sem recalibrar.

## Atualização visual 1.3.28 — interface inspirada na referência enviada

Nova camada de apresentação sobre a aplicação existente: cabeçalho azul com identidade TJSP, navegação lateral para Execução/Histórico/Relatórios/Configurações, cartões de total/válidos/pendências da planilha, botões com ícones, indicadores coloridos de Status, caixas de seleção na tabela e progresso com porcentagem. O rodapé mantém processo atual, sucessos, erros, tempo decorrido e média.

Os menus utilizam as funções reais existentes: Histórico abre a aba de execução; Relatórios exporta a tabela; Configurações abre a calibração; Ajuda explica os controles. A seleção por caixas permite marcar várias linhas sem Ctrl, marcar intervalos com Shift e selecionar todas pelo cabeçalho. Ctrl/Shift e as quatro colunas editáveis continuam funcionando. Um duplo clique no indicador de Status abre o mesmo editor da célula; os indicadores não alteram o valor original da planilha.

A apresentação está isolada na subclasse `AplicativoVisual`, usada ao iniciar o arquivo principal. Os motores, os métodos de execução/recuperação, a fila de retomada, as quantidades dos resultados, o histórico e as exportações foram preservados. Os ícones são desenhados no próprio aplicativo com Pillow, já utilizado pelo projeto; não há serviço externo nem nova imagem de calibração. Relatórios/configurações e controles de edição são bloqueados durante a execução como antes.

35 testes automatizados locais passaram. O teste da nova interface real em Windows emulado confirmou navegação/exportação, caixas individuais/cabeçalho/Ctrl/Shift, edição dos indicadores e das quatro colunas, exclusão múltipla, controles bloqueados, porcentagem e rodapé. O layout foi verificado em 1366×768, 1280×720 e 1000×680; a janela passa a ter largura mínima de 1000 pixels. Comparação por AST confirmou que os motores e as regras herdadas da 1.3.27 permanecem idênticos.

A revisão visual aguarda avaliação do usuário. A **1.3.26 permanece a última versão aprovada**. Atualize somente `robosisbajud_integrado_5func_v1.PY`, sem recalibrar o SAJ.

## Ajuste 1.3.27 — Resultado sem complemento de estado e erro resumido

Por solicitação do usuário, remove do Resultado o trecho entre parênteses que informava quantas petições estavam sem estado identificado. Exemplo: `Concluído: 1 petição com sigilo removido | 1 decisão com sigilo removido | Todas as peças liberadas`.

As quantidades de retiradas salvas continuam corretas e preservadas nas retomadas. O diagnóstico de estado não identificado permanece nos logs/detalhes das ações, sem aparecer no resumo final da tabela ou dos relatórios. Se nenhuma retirada foi salva e houve estados não identificados, apresenta `0 petições com sigilo removido`; não presume ausência de sigilo. As ausências confirmadas continuam como `sem petições sigilosas` e `sem decisão sigilosa`.

Os erros na tabela e nos relatórios passam a mostrar somente `Erro! Ações concluídas: ... | Não concluídas: ...`, com os nomes das ações realmente concluídas e pendentes. Quando não houver ações em um dos grupos, mostra `nenhuma`. A causa técnica e a etapa da falha continuam no histórico/log; o erro continua sendo erro nos contadores e na fila Retomar erros. Paradas manuais mantêm sua identificação própria.

35 testes locais passaram. A interface em Windows emulado também confirmou os textos de sucesso/erro na tabela, nos relatórios CSV/XLSX e a manutenção da fila de erros.

Nenhuma rotina de automação, recuperação, contagem, imagem ou calibração foi alterada. A **1.3.26 permanece aprovada e registrada como referência estável**. Basta substituir o arquivo principal integrado.

## Referência estável e última versão aprovada: 1.3.26

**Aprovada pelo usuário:** “1.3.26 Aprovada”. Código aprovado: `10be51c5ac1d013ac1622b011bbab9842666dab6`. Esta passa a ser a referência estável para próximas alterações e eventual restauração. A imagem apresentada mostra Petição, Decisão e Liberar peças selecionadas, com Ignorar erros marcado.

Este registro preserva o código, as imagens e as calibrações da versão testada. Não requer novo download. Combinações ainda não testadas continuam sujeitas à validação específica. As notas de aprovação anteriores abaixo são históricas.

## Atualização 1.3.26 — Resultado com quantidades e textos padronizados

O resumo final passa a mostrar os textos solicitados, com singular/plural e quantidades confirmadas:

- `Concluído: 1 documento juntado`
- `Concluído: 1 Pendência de Transição de Fila fechada`
- `Concluído: 2 petições com sigilo removido`
- `Concluído: 1 decisão com sigilo removido`
- `Concluído: todas as peças liberadas`

Quando combinadas, apresenta Juntada → Transição de Fila → Petições → Decisão → Liberação, separadas por ` | `, sem alterar a ordem de execução do motor. Exemplo: `Concluído: 1 documento juntado | 1 Pendência de Transição de Fila fechada | 2 petições com sigilo removido | 1 decisão com sigilo removido | Todas as peças liberadas`. A indicação de observação continua aparecendo quando selecionada. Retira do resumo final os complementos técnicos de tela limpa/pesquisa preparada; esses detalhes continuam no histórico.

Ausências seguem como conclusão normal: `sem pendência de Transição de Fila`, `sem petições sigilosas`, `sem decisão sigilosa`, `sem peças aguardando liberação`. Podem aparecer juntas. A conclusão sem trabalho continua contando como sucesso, com Limpar e avanço pelo fluxo aprovado.

Petições usam o contador de retiradas **salvas**, não o número de petições conferidas. Pendências usam a quantidade retornada pelo motor aprovado após encerrar as selecionadas. Na liberação, mantém o texto fixo, sem número. Ações concluídas e retiradas de petições já salvas antes de uma falha preservam suas quantidades nas retomadas: duas retiradas anteriores mais três novas resultam em cinco, sem duplicar ações mantidas. Uma alteração do número do processo descarta os resumos antigos daquela linha. Se há petições com estado não identificado, preserva esse diagnóstico e não declara falsamente que todas estavam sem sigilo.

A tabela, o resumo gravado no histórico e os relatórios CSV/XLSX recebem o mesmo Resultado. As mensagens de erro e os detalhes técnicos individuais das ações permanecem preservados. A implementação acrescenta dados de resumo nos checkpoints; não muda os procedimentos de juntada, transição, petições, decisão, liberação, navegação ou recuperação de erros.

35 testes locais passaram, incluindo o exemplo combinado, plurais, contagem real de salvas, ausências e retomada parcial 2+3. O teste da interface em Windows emulado também confirmou a tabela, os checkpoints e a exportação CSV/XLSX com os textos exatos. A revisão foi aprovada pelo usuário no fluxo testado.

Atualize somente `robosisbajud_integrado_5func_v1.PY`, sem recalibrar. A **1.3.26 foi aprovada e passa a ser a referência estável mais recente**.

## Atualização 1.3.25 — Ignorar erros e Retomar erros

A caixa **Ignorar erros**, abaixo de Abrir tela do SAJ ao iniciar, fica desmarcada por padrão. Sem marcá-la, preserva o comportamento aprovado. Marcada, mantém a falha em Resultado/histórico e tenta preparar o próximo processo por até **20 segundos**. Só avança depois da limpeza/preparação conferida pelas rotinas existentes. Indisponibilidade da árvore ou falha da decisão, por si só, deixam de obrigar a parada se os autos ainda permitem Limpar com confirmação.

Reutiliza o Fechar do cadastro de petições reconhecido, a saída de menu conhecido, a ativação dos autos confirmados e Limpar. Se a falha ocorreu antes de confirmar os autos, tenta recuperar a pesquisa do Fluxo. Não confirma caixas desconhecidas de salvar/descartar. Se o SAJ continuar bloqueado, a limpeza não puder ser conferida ou uma caixa impedir a navegação até o prazo, interrompe com mensagem de SAJ indisponível e preserva o erro original e ações salvas. Parar e a parada de emergência pelo mouse continuam interrompendo imediatamente; não são ignorados. O limite também é verificado nas esperas dos motores integrados de observação e petições.

**Retomar erros**, ao lado de Retomar lote, executa somente as linhas que receberam erro real do motor nesta sessão. Exclui sucessos, processos ainda não executados e textos de erro digitados manualmente na coluna Resultado. Uma linha sai da fila de erros quando concluir com sucesso; se a nova tentativa for interrompida, continua na fila para outra tentativa. Linhas removidas da lista não são executadas. Retomar lote mantém a função de continuar por todos os pendentes, incluindo os não iniciados.

As duas retomadas preservam o tempo acumulado e os checkpoints de ações concluídas, inclusive a proteção contra repetir juntada já concluída. O intervalo parado fica fora do cronômetro. A opção é capturada no início da execução e fica bloqueada durante o trabalho. Não requer conferir a planilha novamente só para marcar/desmarcar Ignorar erros. A fila é da sessão aberta do robô; Conferir novamente ou iniciar novo lote cria outro contexto.

34 testes locais passaram, incluindo erro → limpeza → próximo processo, bloqueio do SAJ com prazo, parada manual/mouse, fila somente de erros reais e recuperação do Fluxo. A interface em Windows emulado, com motor simulado, passou com opção capturada/bloqueada, seleção da única linha falha, checkpoints/tempo preservados e botões sem sobreposição nas larguras 1366/1024/850. A regressão de edição e exclusão também passou. Falta validar esta funcionalidade no SAJ do usuário.

Atualize somente `robosisbajud_integrado_5func_v1.PY`, sem recalibrar. Imagens e módulos de base foram preservados. A **1.3.24 permanece a referência estável aprovada**.

## Referência estável e última versão aprovada: 1.3.24

**Aprovada pelo usuário em 03/12/2026:** “1.3.24 Aprovada”. Código aprovado: `c57c2c69f32ad5fe774e692aa10e4fe843c4a860`. Esta passa a ser a referência estável para próximas alterações e eventual restauração, incluindo o fluxo normal dos processos sem trabalho e a espera restrita à indisponibilidade transitória da árvore.

Este registro preserva o código, as imagens e as calibrações da versão testada. Não requer novo download. Combinações de funções ainda não testadas continuam sujeitas à validação específica. A rejeição da 1.3.23 permanece registrada; as notas de aprovação anteriores abaixo são históricas.

## Correção 1.3.24 — restaura o fluxo aprovado para processos sem trabalho

**A 1.3.23 foi rejeitada pelo usuário.** Sua barreira obrigatória exigia reler o CNJ completo depois de a consulta já ter sido confirmada e podia bloquear uma página aberta corretamente. Ela foi removida integralmente, junto com a exigência adicional de estabilidade/pixels. O código desta correção parte da **1.3.22 aprovada**, preservando consulta, petições, decisão, liberação, Limpar, retomada, métricas e edição/exclusão.

Ausências são resultados normais: sem janela de Pendências e Prazos registra a ausência; sem Peças sigilosas dispensa Cadastro e cadeado; sem peças aguardando liberação dispensa o comando de liberar. Quando não há nenhuma tarefa aplicável, mantém o resumo **Concluído** com os motivos, contabiliza sucesso, limpa e segue ao próximo processo. Não exige que nenhuma dessas janelas ou peças exista.

O detector de árvore aprovado foi preservado. Ao redor dele foi acrescentada somente uma espera de até **15 segundos quando a árvore/página estiver efetivamente indisponível** no mesmo SAJ (por exemplo, janela de pendências terminando de fechar ou árvore desabilitada). Se já estiver disponível, retorna imediatamente, sem espera mínima nem nova leitura de cabeçalho, OCR ou pixels. Não repete consulta, Tab, F12 nem ações concluídas. Outro programa ativo, ambiguidade de árvore ou página fechada continuam sendo erro. Esgotado o prazo de indisponibilidade, mantém o processo e a tela, sem presumir ausência de peças.

33 testes locais passaram. O teste novo percorre duas linhas com as quatro opções Transição/Petição/Decisão/Liberação marcadas e sem trabalho: ambas concluem com sucesso, limpam e avançam, sem abrir Cadastro/cadeado nem acionar liberação. Também cobre retorno imediato com árvore disponível, fechamento de modal, árvore tardia, timeout e parada. O teste com controles Win32 reais em Windows emulado passou sem nova leitura do cabeçalho/pixels ou cliques/teclas na espera; a regressão da interface de retomada/edição/exclusão também passou. São testes locais e emulados; a correção foi aprovada pelo usuário no SAJ.

Atualize somente `robosisbajud_integrado_5func_v1.PY`, sem recalibrar. A **1.3.24 foi aprovada e passa a ser a referência estável mais recente**. As notas abaixo da 1.3.23 descrevem a estratégia rejeitada e substituída.

## Histórico rejeitado: 1.3.23 — aguardar o carregamento dos autos após consulta e pendências

Depois da primeira abertura e de cada consulta seguinte por Tab, antes de conferir Peças sigilosas ou iniciar ações nos autos, aguarda até **30 segundos** pela prontidão do processo. Sai assim que confirmar o CNJ completo solicitado, a página do mesmo SAJ visível/habilitada, a árvore superior acessível com itens visíveis e sua identidade/geometria/aparência estáveis por pelo menos **0,75 segundo**. Não impõe 30 segundos fixos a cada processo.

O histórico do problema da 1.3.22 mostrou a tentativa de conferir a árvore imediatamente após encerrar a janela de pendências. A indisponibilidade transitória é agora aguardada nesse ponto, incluindo página/árvore desabilitada, número anterior no cabeçalho, itens ainda vazios ou mudando, janela de pendências terminando de fechar e controles nativos recriados. A leitura do CNJ usa o cabeçalho nativo aprovado, com a alternativa visual existente. A árvore não vazia é conferida pelo contraste de traços no interior, excluindo bordas e a barra, sem depender da cor da seleção nem de novas imagens.

A nova conferência não repete Tab, F12, pesquisa, cliques de foco ou ações concluídas. Mantém o monitoramento de pendências existente e os checkpoints da retomada. Outro programa em primeiro plano continua interrompendo. Se o prazo terminar, mantém o lote neste processo, sem limpar a tela nem dispensar funções por presumir ausência de peças. O histórico registra o motivo e o tempo efetivo de espera.

33 testes automatizados locais passaram. O novo teste reproduz janela fechando, atrasos de CNJ/página/árvore/itens, árvore vazia, troca de HWND, aparência mudando, prazo e parada. Um teste com controles Win32 reais em Windows emulado também passou: modal → cabeçalho inicialmente de outro número → árvore desabilitada → itens estáveis, sem cliques/teclas da conferência. A regressão da interface de retomada/edição/exclusão também passou nesse ambiente. São testes de uma interface local; falta validar esta correção no SAJ do usuário.

A **1.3.22 permanece a referência estável aprovada**. Atualize somente `robosisbajud_integrado_5func_v1.PY`. Imagens, calibrações, tempos de liberação, interface e procedimentos das ações foram preservados.

## Referência estável e última versão aprovada: 1.3.22

**Aprovada pelo usuário em 03/12/2026:** “1.3.22 Aprovado”. Código aprovado: `97fe5de65c045ac73c830a9ff110cf4afec78dcd`. Esta passa a ser a referência estável para próximas alterações e eventual restauração, incluindo retomada do lote com tempo acumulado, edição das quatro colunas e exclusão múltipla.

Este registro preserva o código, as imagens e as calibrações da versão testada. Não requer novo download. Combinações de funções ainda não testadas continuam sujeitas à validação específica. As notas de aprovação anteriores abaixo são históricas.

## Atualização 1.3.22 — retomar lote, editar colunas e excluir várias linhas

**Retomar lote** reativa a execução na mesma sessão do robô, incluindo o primeiro processo com erro/interrompido ou ainda pendente. Preserva a ordem e não repete processos concluídos com sucesso, mesmo que existam sucessos depois de uma falha recuperável. O andamento continua relativo ao lote original. O botão fica habilitado somente com o motor parado e processos pendentes ainda presentes na lista.

O cronômetro acumula os trechos de execução e exclui o intervalo parado entre tentativas. Os contadores e a média são mantidos por processo: se uma linha com erro terminar com sucesso na retomada, seu resultado substitui o erro, sem duplicar a contagem. Iniciar lote e Executar selecionado continuam começando uma nova execução com métricas zeradas. A retomada não persiste após fechar o aplicativo; Conferir novamente inicia uma nova conferência e descarta o ponto de retomada. Mudanças na planilha/ações/pasta exigem nova conferência.

Checkpoints registram as ações que já terminaram no processo interrompido, inclusive quando a gravação do histórico falha depois da ação. A retomada mantém essas ações e executa as pendentes, usando os mesmos procedimentos de navegação aprovados. Juntada já concluída nesta sessão não é repetida. Se houve uma tentativa de juntada sem conclusão confirmada, mantém a confirmação de revisão no SAJ antes de repetir, para evitar PDF duplicado. Corrija a causa do erro e feche caixas pendentes no SAJ antes de retomar.

Todas as quatro colunas (**Processo, Status, Código e Resultado**) podem ser editadas por dois cliques na célula ou F2 na última coluna clicada. Enter/Tab salva e Esc cancela. Processo exige 20 dígitos e não aceita duplicados; Código mantém sua validação e pode ser editado também sem Juntar PDF. Ao mudar Processo, o PDF correspondente é procurado novamente e checkpoints daquela linha são descartados. As edições valem nesta sessão e são reaplicados ao Conferir a mesma planilha; não alteram o Excel original. Resultado é uma anotação: escrevê-lo manualmente não registra sucesso, não muda os contadores e não faz o robô pular o processo na retomada.

A seleção múltipla usa **Ctrl+clique**, **Shift+clique** para intervalos e **Ctrl+A** com foco na tabela. Remover da lista ou Delete exclui todas as selecionadas, preservando a exclusão apenas da lista do robô. Edição, exclusão e retomada ficam bloqueadas enquanto o motor executa.

32 testes locais passaram, incluindo checkpoints, tempo acumulado sem pausa, retomada com PDF já concluído, proteção de tentativa incerta e assinatura divergente. A interface real em Windows emulado passou com motor simulado: falha na segunda linha → retomada inclusiva sem repetir a primeira → sucesso nas restantes, contadores e relógio preservados, edição de quatro colunas, validação de entrada e exclusão múltipla. Também passou a regressão da interface de ações. Os procedimentos de automação aprovados foram preservados por comparação AST; foi acrescentado um adaptador de checkpoints/ações já concluídas. A versão 1.3.22 foi aprovada pelo usuário e passa a ser a referência estável mais recente.

Atualize somente `robosisbajud_integrado_5func_v1.PY`. Imagens, calibrações e módulos de base foram preservados.

## Referência estável e última versão aprovada: 1.3.21

**Aprovada pelo usuário em 03/12/2026:** “1.13.21 aprovado!”, referência à versão atual **1.3.21**. Código aprovado: `dd9e8aae753e629bf34d883dacc57d2700ae93c4`; repositório com as duas imagens originais calibradas: `a7f4558b6bba6c0c38dee0c86f163c42038f16c5`. Esta é a nova referência estável para próximas alterações e eventual restauração, incluindo cronômetro, média por processo concluído com sucesso e contadores de sucessos/erros.

Este registro preserva o código, as imagens e as calibrações testadas. Não requer novo download. Combinações de funções ainda não testadas continuam pendentes de validação específica. As notas de aprovação anteriores abaixo são históricas.

## Imagens calibradas do menu lateral incluídas

As capturas originais enviadas pelo usuário em 03/12/2026 estão em `imagens_saj/sigilo_menu_oculto.png` (10 × 10 pixels) e `imagens_saj/sigilo_cadeado_menu.png` (34 × 22 pixels). Foram preservadas byte a byte, sem redimensionamento ou mudança de cores, e acompanham o download completo do repositório. A busca alternativa pelo menu pode usá-las diretamente. Em outra máquina, o reaproveitamento depende de escala e aparência compatíveis com a captura; não substitua esses arquivos por imagens ampliadas.

Este acréscimo preservou o código da 1.3.21, posteriormente aprovada pelo usuário. As notas históricas abaixo que indicam ausência desses PNGs são anteriores ao recebimento das capturas.

## Atualização 1.3.21 — tempo e resultados da execução

O rodapé mantém o andamento atual/total e mostra **Concluídos com sucesso**, **Erros**, **Tempo decorrido** e **Tempo médio por processo**. O cronômetro inicia automaticamente ao começar uma execução válida (lote ou selecionado), incluindo a espera inicial de 5 segundos. Usa relógio monotônico, sem depender de ajustes do relógio do computador, e atualiza a apresentação a cada 250 ms.

A média é **todo o tempo decorrido dividido pelo número de processos concluídos com sucesso**. O tempo gasto em erros e recuperação faz parte do tempo total, mas processos com erro não entram no divisor. Sem sucesso, mostra “—”. Um processo com várias ações conta uma vez. Falha na gravação do histórico substitui o sucesso provisório por erro. Interrupções manuais não contam como sucesso nem erro.

No fim ou na interrupção efetiva, os valores ficam congelados para consulta; o botão Parar apenas solicita a parada, e o tempo continua até o motor encerrar. Cada nova execução válida zera as métricas. Preparação recusada não inicia nem zera o cronômetro. Processos não elegíveis ou não executados não entram nos contadores.

A alteração é de interface e métricas: rotinas de automação do SAJ, módulos de base, imagens, calibrações e tempos de liberação permanecem preservados. Basta substituir o arquivo principal. A **1.3.21 foi aprovada pelo usuário** e passa a ser a referência estável mais recente.

31 testes automatizados locais passaram, incluindo métricas e regressões das funções existentes. A interface foi conferida em Windows emulado, com início, encerramento, reinício e rodapé sem sobreposição em larguras de 1366 e 1024. A comparação por AST confirmou que os motores de automação permanecem idênticos aos da 1.3.20 aprovada. A nova apresentação foi aprovada pelo usuário.

## Referência estável e última versão aprovada: 1.3.20

**Aprovada pelo usuário em 03/12/2026:** “1.3.20 aprovada!”. Código aprovado: `14cadf7b8e87c913efafffaf0cc28c85efa882d1`. Esta passa a ser a referência estável para próximas alterações e eventual restauração.

Este registro preserva o código, as imagens e as calibrações da versão testada. Não requer novo download. Combinações de funções ainda não testadas continuam pendentes de validação específica. As notas de aprovação anteriores abaixo são históricas.

## Correção 1.3.20 — barra separada não significa árvore encoberta

A verificação do clique da 1.3.19 exigia que WindowFromPoint devolvesse a árvore ou um filho dela. Barras VCL podem ser controles irmãos da árvore, ou o hit-test não cliente pode ser atribuído ao painel pai. A validação agora aceita essas estruturas para o clique na barra, exigindo mesma página/raiz do SAJ, mesmo processo Windows, controle visível e habilitado e ponto dentro do retângulo confirmado. Não estende essa exceção ao clique no texto da primeira linha.

Continua rejeitando toolbar, popup de outra página, outro programa, barra inferior e pontos efetivamente encobertos. Aguarda até 2 segundos quando o ponto ainda não está disponível. Se a árvore for recriada ou reposicionada nesse intervalo, relê a identidade e as coordenadas antes de clicar. Havendo árvores sobrepostas durante a troca de controles, usa o hit-test para confirmar a que está efetivamente visível. Se não conseguir, interrompe neste processo, preservando a tela e as ações anteriores. O histórico passa a registrar ponto, retângulo e classe/HWND encontrados quando a espera falha.

30 testes automatizados locais passaram, incluindo ScrollBar irmã, painel pai, carregamento, reconstrução da árvore e bloqueios de controles alheios. O teste Windows/Wine também confirmou o clique físico com um ScrollBar real criado como irmão da árvore, reproduzindo a estrutura que a validação anterior recusava, além do caso sem barra. São testes de uma interface local, não do SAJ real. No cenário com barra, validam a preparação e o clique; o fluxo completo de arraste/liberação foi verificado nos testes simulados.

Nenhuma imagem ou calibração foi alterada. A correção foi aprovada pelo usuário no SAJ; a 1.3.20 passa a ser a referência estável mais recente.

## Correção 1.3.19 — clique físico antes de conferir a rolagem

Parte da base aprovada 1.3.17 e substitui a tentativa da 1.3.18. Identifica a árvore SUPERIOR pelos controles nativos do Windows nos autos confirmados, sem depender da imagem nem da cor de Exibir em ordem cronológica. Antes de conferir a rolagem:

- Com barra útil: clica no centro do polegar informado pelo Windows, validando que o retângulo e o ponto pertencem à árvore superior. O clique não precisa do cálculo de destino de um arraste.
- Sem barra útil: clica no texto do número do processo na primeira linha da árvore, fora da caixa de seleção.

Depois mantém o tratamento de rolagem e as ações selecionadas. A referência de posição usada pelos métodos aprovados é obtida da própria árvore, sem buscar a imagem do ComboBox. Coordenadas são convertidas para int nativo antes de entrar nas APIs de entrada. Não envia teclas ao menu de ordenação nem muda sua opção. A liberação conserva 2 segundos antes do Alt+L e 8 depois.

Se árvore/rolagem não puderem ser confirmadas, interrompe o lote no processo atual, sem limpar e sem repetir o erro em várias linhas. Mantém ações anteriores já salvas. Não exige novas imagens nem recalibração.

### Validação realizada

29 testes automatizados locais passaram, incluindo fundo azul/branco com/sem barra, prioridade da árvore superior, clique antes da busca, rolagem, ausência de sigilo seguida da rotina real de Liberar peças/Alt+L, coordenadas int e interrupção sem avançar.

O teste test_clique_arvore_windows.py também foi executado em Windows emulado/Wine com ComboBox e SysTreeView32 reais, numa interface local de teste. Confirmou clique físico na barra com 40 itens e na primeira linha com dois itens, opção cronológica preservada e árvore reconhecida sem a imagem da ordenação. A verificação do clique com barra não equivale a validar todo o arraste do SAJ nesse ambiente; o arraste e o fluxo completo foram exercitados nos testes locais simulados.

Ainda falta testar a 1.3.19 no SAJ real. A 1.3.17 permanece a referência estável aprovada pelo usuário. Os testes específicos da estratégia substituída da 1.3.18 foram removidos e substituídos pelos testes do clique físico e da identificação nativa.

## Referência estável e última versão aprovada: 1.3.17

**Aprovada pelo usuário em 03/12/2026 como a melhor versão até agora.** A mensagem “1.13.17 aprovada” se refere à versão atual **1.3.17**. Código aprovado: `b5e9b99808a2581a9fbd7621c9af72fc8f3ffb18`. Esta é a base estável para próximas alterações e eventual restauração.

Código, imagens e calibrações foram preservados. A liberação mantém 2 segundos entre o botão e Alt+L, e 8 segundos após Alt+L. Este registro de aprovação não requer novo download. Combinações ainda não testadas continuam sujeitas à validação específica.

As notas abaixo são históricas: menções a 1.3.16 ou 1.3.8 como última aprovada foram superadas por este registro.

## Atualização 1.3.17 — intervalo para liberar peças

Por solicitação do usuário, o integrado aguarda **2 segundos** entre clicar no botão Liberar peças e enviar **Alt+L**, em vez de 4 segundos. A espera de **8 segundos depois do Alt+L** para gravação automática permanece. Nenhuma imagem ou calibração foi alterada. O módulo de base foi preservado; basta atualizar o arquivo principal integrado.

Passaram os testes da rotina real de liberação (pausa=2 e gravação=8), das rotas de consulta e da ordem/integração entre ações. A 1.3.16 continua registrada como a última versão aprovada pelo usuário; esta revisão incorpora somente o novo tempo solicitado.

## Versão mais recente aprovada: 1.3.16

**Aprovada pelo usuário em 03/12/2026 após teste no SAJ:** “Tudo ok com essa versão, pode aprovar”. Código aprovado: `d5042d60d5b97ec3b7a48996d6ae971f92429879`. A 1.3.16 passa a ser a referência aprovada, incluindo a alternativa pelo menu lateral e a distinção entre cadeado ativo escuro e ícone cinza desabilitado.

Este registro preserva exatamente o código, as imagens e as calibrações da versão testada. Não requer nova instalação. As combinações de funções e a execução de todas simultaneamente que ainda não tenham sido testadas continuam pendentes; a aprovação é vinculada ao fluxo executado pelo usuário.

As notas abaixo são históricas. Menções anteriores a “última aprovada 1.3.8” ou à validação pendente desta correção foram superadas por este registro.

## Correção 1.3.16 — distinguir cadeado ativo do cinza no menu

Ao abrir a pequena seta, tenta delimitar a busca pelo retângulo da janela popup do próprio SAJ. Dentro dessa área, considera as correspondências de forma, mas só aceita o candidato cujos traços do CORPO do cadeado continuam escuros, como na referência ativa. Descarta o ícone cinza desabilitado. Não usa somente a seta preta ou a borda do botão como evidência de atividade. Uma correspondência por correlação, isoladamente, não decide o clique.

Se houver um único cadeado ativo, segue para sua seta e Remover sigilo. Se ambos forem cinza ou houver dois realmente ativos, interrompe sem escolher por ordem de posição. O caminho do cadeado visível na barra permanece igual. A busca ampliada da pequena seta no rodapé da 1.3.15 foi mantida.

28 testes automatizados locais passaram. O cenário novo inclui dois cadeados de mesma forma, um ativo e outro cinza, com posições invertidas e fundo de hover, dois cinzas, dois ativos, cinza com seta preta e popup de outro processo. As imagens de teste são geradas em memória, não substituem imagens calibradas. As capturas sigilo_menu_oculto e sigilo_cadeado_menu foram preservadas e continuam sendo utilizadas. Validação no SAJ real pendente; 1.3.8 permanece a última aprovada pelo usuário.

## Correção 1.3.15 — localizar a setinha no rodapé

A busca da pequena seta do menu agora usa o rodapé da barra superior e inclui sua borda abaixo do retângulo da árvore. A área antiga podia cortar o botão junto ao divisor de painéis. Procura primeiro pela imagem calibrada; se a cor do fundo impedir a correspondência, compara os traços escuros dessa mesma imagem. Exige uma correspondência única na lateral da árvore superior. A seta horizontal da árvore e a seta no fim da barra inferior não participam do clique. O histórico registra a área usada e as dimensões da referência para diagnóstico.

Mantém o caminho: decisão selecionada → procurar cadeado direto → se ausente, abrir pequena seta lateral → cadeado ativo no menu → Remover sigilo. Nenhum clique é enviado se o alvo não estiver identificado ou disponível no SAJ. Falhas mantêm o lote neste processo.

As capturas opcionais sigilo_menu_oculto e sigilo_cadeado_menu da 1.3.14 continuam sendo usadas. Não há novas imagens nem substituição de calibração. A imagem da setinha deve conter somente o pequeno botão com o desenho da seta.

27 testes automatizados locais passaram, incluindo reprodução com botão abaixo do limite antigo da árvore, fundo cinza/hover azul, exclusão da seta inferior, ausência e ambiguidade, além das regressões da sequência de petições/decisão e liberação. As imagens de teste são geradas apenas em memória; não são modelos de produção. Validação no SAJ real pendente. A 1.3.8 permanece a última aprovada pelo usuário.

## Atualização 1.3.14 — alternativa pela pequena seta lateral

Mantém a base 1.3.13, incluindo a confirmação do processo pelo cabeçalho. Ao retirar sigilo da decisão, procura primeiro o cadeado ativo na barra da árvore superior. Somente se não aparecer, abre a pequena seta lateral, procura o cadeado ativo horizontal no menu próximo à seta e clica na seta à direita do cadeado para acessar Remover sigilo. Confere que o menu pertence ao mesmo SAJ. Falhas mantêm o lote neste processo. O caminho direto não consulta nem exige imagens novas.

### Calibração opcional para o menu

Em **Calibrar imagens → Demais funções**, capture apenas se ainda não tiver:

- `sigilo_menu_oculto.png`: o pequeno botão de seta para baixo no fim da barra lateral da árvore superior; não capturar a seta do painel inferior de peças aguardando liberação.
- `sigilo_cadeado_menu.png`: primeiro selecione a decisão, depois abra a pequena seta e capture somente o botão horizontal do cadeado ATIVO com a seta à direita, sem os outros botões nem a linha Adicionar ou Remover Botões.

As capturas opcionais feitas na 1.3.11 podem ser reaproveitadas. As imagens antigas foram preservadas. Os PNGs novos dependem de captura na máquina do usuário; não foram adicionados modelos artificiais. Se faltarem as capturas e o cadeado estiver oculto, o histórico orienta a calibração, sem clique em posição presumida.

### Verificação

28 testes passaram: 26 automatizados locais e 2 em Windows emulado/Wine (interface e árvore nativa). Incluem caminho direto, menu alternativo, ausência de calibração, seta encoberta, cadeado ausente, menu de outro processo, cabeçalho sem raiz visível, liberação sem sigilo, Cadastro e F5. Comparação por AST confirmou que apenas tratar_sigilo e o novo localizar_cadeado_da_decisao mudaram no MotorIntegrado. Os demais métodos do motor da 1.3.13 foram preservados.

Validação no SAJ real pendente. A 1.3.8 permanece a última versão aprovada pelo usuário para Petição + Decisão. O relatório VALIDACAO_1_3_13.md é o registro histórico da base anterior.

## Correção 1.3.13 — cabeçalho dos autos e liberação sem sigilo

Após a espera inicial do F12, tenta confirmar os autos pelo título e pelas duas caixas nativas do número no cabeçalho: número/ano e foro, exigindo o CNJ completo da planilha. O sequencial da terceira caixa não participa. Confere posição, alinhamento e origem dos dois campos na janela ativa, e o contêiner comum da página. Não depende da raiz visível na árvore, que pode estar rolada. O rótulo guardado aponta para a primeira caixa real nas consultas seguintes. Se os campos não oferecerem texto nativo, mantém a alternativa por imagem.

Na alternativa OCR, usa posições por palavra para juntar os trechos do CNJ, tolerando pequenas diferenças de baseline entre as caixas, sem aceitar outro número. Sem Peças sigilosas, continua dispensando Cadastro/cadeado e executando Liberar peças se selecionada. A rotina de liberação não foi alterada.

Oito testes simulados passaram. O cenário de regressão percorreu a abertura com cabeçalho nativo e raiz não visível → ausência de sigilo → rotina real Liberar peças/Alt+L → limpeza. Foro divergente, outro título, campos encobertos e outro programa foram rejeitados. Validação no SAJ pendente; 1.3.8 permanece a última aprovada. Não requer novas calibrações.

## Atualização 1.3.12 — base 1.3.9, espera após o primeiro F12

Aguarda pelo menos 2 segundos depois do F12, mantendo a verificação de pendências nesse intervalo, antes de procurar o campo nos autos. Se o ponto do campo ainda estiver encoberto ou associado a outra janela enquanto o SAJ continua ativo, descarta essa leitura e tenta novamente dentro do prazo de abertura, sem repetir F12 ou a consulta. Outro programa em primeiro plano continua bloqueando a confirmação. A espera só pertence à primeira abertura; processos seguintes continuam por Limpar e preencher Processo nos mesmos autos.

A mudança foi aplicada diretamente sobre a 1.3.9 restaurada. No MotorIntegrado, somente os métodos reconhecer_autos_na_tela e consultar_fluxo_e_abrir_autos foram alterados. As rotinas de Cadastro, F5, decisão/cadeado, liberação e calibração permanecem iguais às da base. Não inclui o menu oculto da 1.3.11.

Sete testes simulados passaram, incluindo espera mínima, leitura temporária inválida, F12 único, outro programa e prazo, além das regressões da sequência de sigilo. Validação no SAJ pendente. A 1.3.8 continua a última aprovada para Petição + Decisão.

## Atualização 1.3.9 — em validação

Antes de Retirar sigilo/Petição ou Decisão, leva a árvore de documentos ao fim e verifica a presença do grupo Peças sigilosas. Se o grupo não existir, dispensa Cadastro e cadeado e segue as demais ações selecionadas. Uma falha ao chegar ao fim da árvore continua sendo erro, sem presumir ausência. Se o grupo existir, preserva Cadastro/petições → fechar → autos/F5 → decisão pelo cadeado. Não classifica os documentos por OCR.

Durante o Cadastro de Petições, identifica a janela Pendências e Prazos do Processo pelo título e pelo processo Windows dos autos confirmados. Envia um Enter para fechar, sem selecionar ou encerrar pendências. Não envia Enter em outros diálogos e não repete enquanto a mesma janela está fechando. Esta mudança está no adaptador integrado; o motor avulso aprovado e as imagens/calibrações permanecem intactos.

Nove testes passaram, incluindo grupo presente/ausente, outras ações após ausência, falha de rolagem, popup de pendências, outro programa e outros títulos. Validação no SAJ pendente. **A versão 1.3.8 continua sendo a mais recente aprovada**, especificamente para Petição + Decisão.

## Versão mais recente aprovada: 1.3.8

**Aprovada pelo usuário no SAJ em 03/12/2026, com somente Retirar sigilo/Petição e Retirar sigilo/Decisão marcadas, executadas juntas.** Sequência validada: Cadastro → conferir/retirar sigilo das petições → fechar → autos/F5 → decisão → cadeado → Remover sigilo → preparar o próximo processo. Código aprovado: `0eb13f9902f13225c1ccb324f69b81c1ceb37a9f`. Esta aprovação não altera o código nem as calibrações.

**Pendentes:** execução de todas as funções disponíveis ao mesmo tempo e outras combinações de duas ou mais funções. A aprovação desta dupla não valida automaticamente combinações com Encerrar pendência, Juntar PDF, Liberar peças ou Mudar observação. As funções ainda em preparação continuam inativas.

As notas de desenvolvimento abaixo descrevem o histórico anterior à aprovação; referências à validação pendente do par Petição + Decisão foram superadas por este registro.

## Correção 1.3.8 — decisão identificada, cadeado ativo, Remover sigilo

A decisão é identificada na primeira linha abaixo de Peças sigilosas e recebe um clique direcionado nos autos ativos. Em seguida, confirma a imagem do cadeado ativo na barra dessa árvore e sua disponibilidade antes de clicar. A cor azul deixou de ser condição obrigatória nessa passagem. O menu Remover sigilo precisa pertencer ao mesmo processo Windows dos autos confirmados. Após o clique, o menu deve encerrar e os autos voltar a ficar disponíveis.

Se o alvo, o cadeado ou o menu não puderem ser confirmados, ou a operação deixar uma caixa aberta, interrompe o lote no processo atual, sem limpar a tela ou consultar o próximo. Preserva ações anteriores já salvas.

Mantém Cadastro/petições → fechar → autos/F5 → decisão pelo cadeado. Oito testes passaram, incluindo decisão clicada + cadeado ativo com detector de azul falso, menu alheio, cadeado indisponível e menu que permanece aberto. Testes são simulados; validação no SAJ pendente. Imagens, calibrações e os demais módulos foram preservados. As notas de 1.3.7 sobre azul obrigatório são históricas.

## Correção 1.3.7 — confirmação da decisão selecionada

A seleção azul não exige mais o mesmo tom da máquina usada na calibração. Na primeira linha abaixo de Peças sigilosas, procura a palavra pela imagem calibrada e, como alternativa, pela forma das letras em máscara de texto. Confirma separadamente que o fundo do próprio rótulo está azul e pertence aos autos ativos. A rotina aprovada continua então para cadeado → Remover sigilo. Não aceita texto sem seleção, fundo cinza nem um retângulo azul sem a palavra. Não altera o motor de petições, as imagens ou as calibrações.

Regressão simulada com a rotina real de decisão e três tons de seleção passou até os cliques em cadeado e Remover sigilo. Falta validar no SAJ. A sequência Cadastro/petições → fechar → autos/F5 → decisão da 1.3.6 permanece.

## Sequência vigente — 1.3.6

Com **Petição** marcada: abrir sempre Cadastro → Petições, conferir cada petição, retirar o sigilo quando habilitado/marcado e salvar cada alteração. Fechar o cadastro, reativar os autos, enviar F5 uma vez e aguardar atualização. Com **Decisão** marcada: conferir visualmente a decisão dentro de Peças sigilosas e executar seleção azul → cadeado → Remover sigilo. Só então seguir às demais ações e ao próximo processo. As duas opções continuam independentes.

O OCR da árvore não decide mais abrir o Cadastro nem pular a decisão. Corrige o caso em que “Decisão” foi lida como “Decbão” e a rotina do cadeado não foi chamada. Preserva o motor de petições aprovado, as imagens e a calibração. Testes simulados passaram; validação desta sequência no SAJ pendente. As notas históricas de pré-filtro abaixo foram substituídas por esta regra.

Código completo do robô integrado, com os módulos auxiliares, 55 imagens gerais e a calibração aprovada de petições.

## Correção 1.3.2 — somente filhos de Peças sigilosas

Pedidos já liberados, acima do grupo, não devem acionar Cadastro. Decisão e suas páginas também não são outra petição. A revisão recorta a captura a partir de Peças sigilosas antes de enviá-la ao OCR e usa as posições individuais das palavras para separar rótulos e ícones. Agrupa palavras pela mesma altura, exclui páginas descendentes e ignora símbolos/letras curtas de ícones que o OCR possa colocar antes de Decisão ou Página.

**Somente Decisão + páginas:** dispensa Cadastro e segue à ação da decisão. **Outra peça como filha do grupo:** abre Cadastro e usa a Beta 14 aprovada. Rótulos acima do grupo ficam fora da captura. Ao rolar, confirma avanço para baixo antes de classificar a faixa seguinte. O histórico informa os rótulos reconhecidos dentro do grupo, para tornar a decisão do filtro verificável.

Também foi ajustada a confirmação do campo Processo depois do F5: um rótulo/campo somente leitura não significa que a página perdeu o foco. O robô confere a página e a origem do ponto, respeita o prazo de espera e pode reaprender a posição pelo mesmo CNJ se necessário, sem repetir F5 ou Salvar. Outro aplicativo em primeiro plano continua bloqueando as teclas.

As rotas da 1.3 foram mantidas: primeiro processo por Fluxo/Alt+C/F12, próximos por Limpar nos mesmos autos e Digitalização somente para PDF. Substitua apenas `robosisbajud_integrado_5func_v1.PY`; imagens, calibrações e módulos aprovados foram preservados.

O teste reproduz pedidos liberados acima, só decisão com duas páginas dentro, ícones lidos como O/Q/□, continuação para a decisão sem instanciar o cadastro e uma petição realmente dentro do grupo. A revisão ainda precisa ser validada no SAJ.

## Correção 1.3.1 — confirmar os autos já abertos pelo F12

O usuário confirmou que a pesquisa e o F12 abriram os autos. A versão 1.3 parava porque a confirmação dependia do título nativo da janela e da imagem antiga do rótulo Processo.

A versão 1.3.1 mantém a consulta e acrescenta uma confirmação visual local: identifica Visualização de Autos (ou suas abas próprias), confere o número completo do processo na tela e encontra o contêiner real a partir do campo Processo. Uma legenda pequena não é tratada como a janela inteira. Usa o OCR local do Windows já empregado na lista virtual; não há nova biblioteca nem novas imagens.

O rótulo do campo é aprendido na fonte/tamanho atuais e guardado relativamente à página confirmada. As próximas linhas continuam usando essa mesma página, Limpar e o próximo número, sem nova pesquisa/F12/OCR da tela. Caso a página seja fechada ou encoberta, não procura um campo parecido em outra tela para digitar.

Após confirmar os autos, prossegue para Peças sigilosas e as ações marcadas. O erro de reconhecimento não é mais descrito como falha do F12. Imagens, calibrações, Beta 14 e demais módulos foram preservados. Substitua somente `robosisbajud_integrado_5func_v1.PY`.

O teste simula a tela aberta sem título nativo nem rótulo PNG coincidente, confirma o CNJ e o contêiner MDI/comum, reutiliza o campo e verifica a passagem às petições. A confirmação visual nova ainda precisa ser validada no SAJ.

## Navegação da versão 1.3 — Fluxo somente na primeira consulta dos autos

Conforme o funcionamento confirmado pelo usuário, **F5 atualiza as peças na Visualização de Autos, mas não produz esse resultado na Digitalização de Peças**. A versão 1.3 separa essas telas.

- **Sem juntada:** o primeiro processo é consultado em Fluxo de Trabalho → Pesquisar (Alt+C), depois F12 abre a Visualização de Autos. Encerrar pendência, Petição, Decisão e Liberar peças são executados a partir dessa página.
- **Próximos processos:** mantém a mesma página de autos aberta, usa Limpar, preenche o próximo número e carrega com Tab. Não repete Fluxo/Pesquisar/Alt+C/F12 a cada linha.
- **Com juntada:** usa Digitalização somente para consultar/importar/salvar o PDF. Se houver ações sobre os autos, limpa e fecha a Digitalização; na primeira passagem consulta pelo Fluxo e F12, nas seguintes reativa a página de autos já aberta e carrega o mesmo número. Só então executa Petição → Decisão → Liberar peças.
- **PDF isolado:** permanece na Digitalização e usa Limpar para a próxima juntada, sem abrir os autos desnecessariamente.
- **Mudar observação:** conserva sua rotina aprovada no Fluxo de Trabalho. Quando selecionada, pode consultar a linha no Fluxo para editar o STATUS; não fecha a página de autos, que será reativada para o próximo processo. Esse retorno pertence à ação de observação, não à abertura dos autos com F12.

O cadastro de petições parte dos autos. Após fechar o cadastro, o integrado reativa **a Visualização de Autos**, clica no processo, envia F5 único, aguarda a árvore e reconfere as peças antes da decisão. Não usa o título da Digitalização para esse F5. A busca inicial de pendências continua em 2 segundos e o tratamento de uma janela encontrada continua normalmente.

A consulta inicial pelo Fluxo é feita uma vez por execução/lista que precise de autos. Se a página for fechada manualmente durante o lote, o robô informa o problema em vez de presumir que outra tela corresponde ao processo. Não é necessário capturar novas imagens: usa os títulos nativos dos autos e as calibrações existentes do Fluxo. Preserve `imagens_saj`, a pasta de petições e os históricos ao substituir somente `robosisbajud_integrado_5func_v1.PY`.

Os testes simulam duas linhas, F12 único, reutilização dos autos, PDF isolado, PDF combinado com as demais ações, ordem por processo, F5 nos autos e ausência de Digitalização sem juntada. A nova navegação ainda precisa ser validada no SAJ.

## Correção 1.2.3 — ativar o processo antes do F5

O usuário validou a identificação das outras peças sigilosas e a entrada no cadastro, retirada, salvamento e fechamento. A passagem seguinte foi ajustada: o integrado reativa a Digitalização, dá foco à árvore por clique, traz a raiz ao topo com Home e clica no número do processo. Só então envia **F5 uma vez**. Aguarda pelo menos 3 segundos e a árvore disponível, com texto e estável em duas capturas, com limite de 15 segundos.

Após a atualização, reconfere Peças sigilosas e só inicia a ação da decisão se uma decisão estiver presente no grupo atualizado. Se não houver decisão sigilosa, registra essa condição e segue para as demais ações. Se a atualização ou reconferência falhar, mantém o resumo das retiradas salvas e interrompe nesse processo.

O F5 do motor avulso é interceptado pelo adaptador integrado, evitando um primeiro F5 sem foco e evitando F5 duplicado. A Beta 14 avulsa continua intacta. O prazo de 2 segundos para procurar Pendências e Prazos foi preservado.

Para atualizar, substitua apenas `robosisbajud_integrado_5func_v1.PY`. Imagens, calibrações e os demais fontes permanecem iguais. A imagem já existente `obs_titulo_digital.png` também é usada na reativação da tela.

Esta passagem ainda requer validação no SAJ. Os testes simulam foco, clique, F5 único, árvore carregando/estável, janela ocupada, timeout e decisão ausente/presente. Os testes de sequência usam interações simuladas e não validam o recarregamento real no SAJ.

## Correção 1.2.2 — lista virtual e pendências

O log da máquina do usuário identificou a classe real **TVirtualStringTree**. Esse controle não responde ao protocolo SysTreeView32; portanto, a revisão 1.2.1 ainda parava na conferência inicial.

A revisão 1.2.2 reconhece essa classe sem enviar mensagens TreeView. Confirma o painel superior, chega ao fim da lista, localiza **Peças sigilosas**, clica no rótulo e usa seta para a direita para abrir o grupo. Lê os rótulos com o **OCR local do Windows**, via Windows PowerShell/WinRT, usando uma captura temporária apenas da lista. A imagem é removida ao terminar e não é enviada a serviços externos. Não exige pacote Python de OCR nem nova calibração. O reconhecimento de texto precisa estar disponível para algum idioma instalado no Windows; uma indisponibilidade é informada como erro, nunca como ausência de petições.

A leitura distingue o recuo dos filhos e as páginas descendentes. Encontrando outras peças além de decisão, abre o cadastro e usa a Beta 14 aprovada para conferir todas as petições. Apenas decisões dispensam o cadastro. Se a leitura não for concluída, interrompe o lote nesse processo e mantém o motivo no resultado; não segue silenciosamente à próxima linha.

A busca inicial por **Pendências e Prazos** fica limitada a **2 segundos**. Com Transição selecionada, o prazo começa no Tab e inclui a pausa de carregamento. Se a janela for encontrada, seu tratamento continua; o limite não interrompe uma pendência que já está sendo tratada. O robô avulso de transição permanece inalterado.

Para atualizar de 1.2/1.2.1, substitua somente `robosisbajud_integrado_5func_v1.PY`. Preserve a pasta de petições, os módulos aprovados, imagens, calibrações e históricos.

Os testes simulam a classe virtual, clique/expansão, OCR com decisão/petição/páginas, rolagem, parada do processo auxiliar e pendências antes/depois dos 2 segundos. O OCR WinRT não está disponível no ambiente Wine usado para os demais testes: **o usuário posteriormente validou a leitura e a retirada/salvamento/fechamento no SAJ; a atualização após esse fechamento segue em validação na revisão 1.2.3**.

## Correção 1.2.1 — leitura de Peças sigilosas

O controle da lista pode ser apresentado pela biblioteca como uma janela genérica, sem o método roots. A verificação agora reconhece classes de árvore, confere o protocolo TreeView e usa explicitamente seu leitor nativo. O grupo Peças sigilosas é trazido à área visível e expandido sempre que estiver recolhido, inclusive se os filhos já puderem ser lidos. Só então classifica todos os itens para dispensar ou abrir o cadastro de petições. Mantém a distinção entre erro de leitura e ausência de sigilo. Ainda requer validação no SAJ.

Para atualizar da versão 1.2, substitua somente `robosisbajud_integrado_5func_v1.PY`. A Beta 14, as imagens e a calibração permanecem iguais.

## Ações da interface

1. **Desdobrar ordem de bloqueio** — opção preparada para desenvolvimento posterior.
2. **Encerrar pendência** — subseções **Transição de Fila** e **Todas**.
3. **Juntar PDF**.
4. **Retirar sigilo** — subseções **Petição** e **Decisão**.
5. **Liberar peças**.
6. **Mudar observação**.

Encerrar pendência e Retirar sigilo são títulos, sem caixas de seleção. Somente seus filhos possuem caixas: Transição de Fila/Todas e Petição/Decisão. Cada filho é selecionado individualmente.

A opção **Petição está disponível**. Desdobrar ordem de bloqueio e Encerrar pendência/Todas continuam em preparação e não executam outras rotinas silenciosamente.

## Integração de petições — versão 1.2

A Beta 14 avulsa foi aprovada pelo usuário. A adaptação ao integrado usa o mesmo processo da linha da planilha, sem abrir a interface avulsa, pedir o número novamente ou repetir a contagem inicial. A integração ainda precisa ser validada no SAJ.

A ordem por linha é: **Encerrar pendência → Juntar PDF → Petições → Decisão → Liberar peças → Mudar observação**. Executa apenas as opções marcadas e só então passa à próxima linha. Petição e Decisão são independentes.

Antes de abrir Cadastro, lê o grupo **Peças sigilosas** na árvore superior. Se estiver ausente, vazio ou contiver somente decisões, dispensa o cadastro de petições. Se houver outros itens, abre Cadastro → Petições Intermediárias e Incidentes Processuais e executa a rotina aprovada. A leitura percorre todos os filhos do grupo e não depende de estarem visíveis na rolagem. Uma árvore ilegível ou de outro processo gera erro, sem ser interpretada como ausência de sigilo. Outros tipos de documento além de decisão também acionam a conferência no cadastro; o quadro Sigilo externo determina cada alteração.

Mantém os salvamentos individuais e a espera mínima de 3 segundos após Salvar, aguardando a liberação do SAJ até 15 segundos. Ao concluir, fecha o cadastro, envia F5 uma vez e confirma a Visualização de Autos antes de seguir. O histórico e o resultado da linha incluem petições conferidas, retiradas salvas e estados não identificados. Uma falha com o cadastro aberto interrompe o lote para conferência; não repete a juntada nem inicia a próxima linha sobre esse cadastro.

Para atualizar uma instalação existente, substitua `robosisbajud_integrado_5func_v1.PY` e `peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py`. Mantenha os demais módulos, as imagens, `peticoes_sigilosas/calibracao_peticoes.json` e os históricos locais. A pasta `peticoes_sigilosas` deve continuar dentro da pasta do integrado. Não é necessário recalibrar por causa da integração.

O botão **Calibrar imagens** agora oferece **Demais funções** e **Sigilo de petições**, preservando as calibrações separadas. Sem Juntar PDF, a etapa de petições requer apenas a coluna Processo; Status continua necessário quando Mudar observação estiver marcado.

A interface mantém a edição de STATUS e Código na tabela e a exportação de relatório em Excel ou CSV.

## Interface SAJ moderno — 02/12/2026

A interface usa o azul institucional do SAJ, painéis brancos, fundo cinza-azulado e fonte Segoe UI. As seis etapas recebem marcadores numéricos e os filhos ficam recuados sob seus títulos, sem caixas nos títulos Encerrar pendência e Retirar sigilo.

Arquivos ficam em uma seção própria da lateral. As opções ainda não implementadas recebem a indicação Em breve no próprio item. Iniciar lote é a ação principal; executar apenas o selecionado, parar e exportar permanecem na barra inferior. As barras de rolagem da tabela aparecem somente quando necessárias.

A lateral foi conferida sem rolagem em janelas 1280×700, 1366×720 e 1366×768. A versão 1.2 mantém esse layout e habilita Petição sem a indicação Em breve.

![Interface SAJ moderno](docs/interface_saj_moderno.png)

Captura da interface durante teste com Python Windows em Wine. A aparência das fontes pode variar conforme o Windows e sua escala.

## Atualizações — 01/12/2026

A juntada com código seguido de Enter foi confirmada como funcionando pelo usuário. Essa rotina foi preservada.

Na etapa Mudar observação, a caixa é identificada por seu contorno na primeira coluna do resultado, inclusive sobre a linha azul; a identificação não depende de o fundo coincidir com a antiga imagem branca.

A seleção segue a regra definida pelo usuário:

- Fundo branco: dois Espaços, com intervalo de 0,5 segundo.
- Fundo azul: um Espaço.
- Se a caixa continuar desmarcada, tenta um clique no centro da mesma caixa.
- Se já estiver marcada, não alterna a seleção.
- Só prossegue para Limpar/Editar observação após confirmar a marcação.

A seleção do processo pela caixa foi confirmada como funcionando pelo usuário.

Na edição da observação, a revisão atual lê diretamente o campo Memo/Edit para conferir o STATUS colado. Se o controle não permitir a leitura direta, tenta Ctrl+C e Ctrl+Insert com seleção completa sem Ctrl+A. Só aciona Salvar quando o texto completo confere, preservando acentos e múltiplas linhas.

O rodapé continua sendo conferido junto com a linha. A correção da conferência do texto/salvamento passou em testes simulados e ainda aguarda validação no SAJ. A rotina aprovada de petições agora é reutilizada pela opção Petição do integrado.

## Executar no Windows

1. Em **Code → Download ZIP**, baixe e extraia todos os arquivos em uma pasta local gravável.
2. Instale Python 3.15 de 64 bits com Tkinter, pip e o comando `py` disponíveis. Esse é o Python utilizado na máquina de origem; a instalação de dependências em outras máquinas ainda precisa ser conferida.
3. Execute `instalar_bibliotecas.bat` uma vez, com internet. Se já possui as bibliotecas, pode manter sua instalação atual.
4. Execute `iniciar.bat`. Utilize **Executar como administrador** quando necessário para interagir com o SAJ.
5. Selecione a planilha e, para juntada, a pasta de PDFs. Confira as linhas e as ações antes de iniciar.
6. Ao iniciar, deixe o SAJ em primeiro plano durante a contagem de cinco segundos. Se Abrir tela do SAJ estiver desmarcado, deixe a Digitalização pronta para juntada ou o Fluxo/Pesquisar pronto para a primeira consulta dos autos.

Este repositório contém os fontes e a lista de dependências. O Python e as bibliotecas não estão embutidos: este conjunto não é o pacote portátil independente de instalação.

## Arquivos que devem ficar juntos

- `robosisbajud_integrado_5func_v1.PY`: iniciar o integrado por este arquivo, usando o BAT.
- `robo_sisbajud_v9.py`: módulo auxiliar da digitalização.
- `robo_observacao_v12.py`: módulo auxiliar de observação.
- `robo_transicao_fila_v1.py`: módulo auxiliar de transição de fila.
- `imagens_saj/`: imagens gerais usadas para reconhecer a interface.
- `peticoes_sigilosas/`: rotina Beta 14, imagens e JSON de calibração, também usados pelo integrado.
- `iniciar.bat`: iniciador.
- `requirements.txt` e `instalar_bibliotecas.bat`: instalação das bibliotecas.
- `VERSAO.json` e `SHA256SUMS.txt`: identificação e conferência dos arquivos.

O integrado adapta em memória os atalhos dos módulos auxiliares e bloqueia Ctrl+A. Inicie pelo integrado para utilizar essa proteção.

## Calibragem e histórico

As imagens fornecidas são as calibragens recebidas da versão integrada. Diferenças de escala do Windows, resolução, tema ou aparência do SAJ podem exigir nova calibragem pelo botão **Calibrar imagens**.

Ao atualizar uma instalação existente, preserve seu `historico_saj_beta.csv` e, se houver, `historico_saj.csv`: eles fazem parte do controle local de execuções. Planilhas, PDFs, relatórios e históricos de processos não estão incluídos neste repositório.

## Verificação

Sintaxe dos fontes conferida. A integração foi testada em simulações de duas linhas, seleção independente, filtro de peças sigilosas, falha parcial e leitura de uma árvore SysTreeView32 real em Windows/Wine. Não substitui a validação no SAJ. A juntada com Enter já foi validada pelo usuário no SAJ. A revisão da seleção foi testada com imagens sintéticas de caixas marcadas/desmarcadas sobre fundo branco/azul, contagem dos Espaços, intervalo de 0,5 segundo, clique de recuperação, confirmação da marcação, coordenadas da região e bloqueio de rodapé sem resultado.

Para repetir o teste, com as bibliotecas instaladas:

```bat
py -3.15 tests/test_consulta_observacao.py
py -3.15 tests/test_texto_observacao.py
py -3.15 tests/test_interface_acoes.py
py -3.15 tests/test_integracao_peticoes.py
py -3.15 tests/test_filtro_arvore_windows.py
py -3.15 tests/test_virtual_e_pendencias.py
py -3.15 tests/test_atualizacao_apos_peticoes.py
py -3.15 tests/test_rotas_fluxo_autos.py
py -3.15 tests/test_reconhecimento_autos.py
py -3.15 tests/test_escopo_pecas_sigilosas.py
```

Os testes simulam as interações; não abrem nem alteram processos no SAJ. O teste do texto cobre leitura direta sem Ctrl+C, STATUS completo com acentos/múltiplas linhas, alternativa Ctrl+Insert, avanço para Salvar/Fechar/Nova pesquisa e bloqueio de texto truncado.

## Robô avulso de sigilo de petições

A [pasta `peticoes_sigilosas`](peticoes_sigilosas/) contém a Beta 14 avulsa aprovada e suas calibrações. O integrado reutiliza seu motor, sem a janela avulsa e sem alterar globalmente as pausas das outras funções. [Contrato e validação da integração](peticoes_sigilosas/INTEGRACAO.md).

### Correção 1.3.3 — leitura local sem bloqueio

A saída JSON do reconhecimento local é recolhida enquanto o PowerShell executa. Isso evita bloquear a confirmação dos autos ou a leitura da árvore quando a resposta com coordenadas por palavra ultrapassa o buffer do canal. Preserva a interrupção pelo usuário e o prazo de leitura. Não exige recalibração. Testes com processos reais e saídas acima de 256 KiB em stdout e stderr passaram; validação no SAJ pendente.

### Correção 1.3.4 — leitura dos descendentes e continuidade até a decisão

Remove o limite máximo de recuo calculado pela altura da imagem de Peças sigilosas. Variações de fonte, DPI e profundidade da árvore não devem descartar a decisão. O OCR continua restrito à faixa do grupo, excluindo documentos liberados acima; páginas são ignoradas. Se houver conteúdo mas nenhum rótulo classificado, aguarda e relê a mesma faixa até três vezes. Se a leitura continuar inconclusiva, registra os rótulos lidos e interrompe sem presumir ausência. A máscara dos ícones fica à esquerda do texto do grupo, evitando cortar letras dos filhos.

Regressão simulada: decisão com duas páginas, recuos de 4 a 52 pixels, expansão tardia e continuidade para a rotina da decisão sem Cadastro. Uma petição interna continua acionando o Cadastro. Não exige novas imagens nem recalibração. Validação no SAJ pendente.

### Correção 1.3.5 — disponibilidade da árvore nos autos

Nos autos previamente confirmados, valida a página pelo HWND, processo e raiz da janela ativa, e confirma que o ponto da tela pertence a essa página. Não exige que um controle filho/decorativo seja a própria janela em primeiro plano. Legendas desabilitadas não invalidam a página; árvore, botões e campos desabilitados continuam bloqueados. Outra janela sobre o ponto, outro programa, página desabilitada e SAJ travado bloqueiam ações. A disponibilidade inicial da lista pode aguardar até 3 segundos, sem alterar o limite de 2 segundos para procurar Pendências e Prazos.

Regressão simulada com a rotina real da decisão: só Decisão e páginas no grupo → Cadastro dispensado → seleção azul confirmada → cadeado → Remover sigilo → menu encerrado. Sete testes passaram. Imagens e calibrações preservadas; validação no SAJ pendente.


Versão 1.4.7: carinha nas barras de título e de tarefas; ícone completo com balança preservado no desktop.


Versão 1.4.8: recuperação do Minutar por linha, seleção normalizada de magistrado, Vara/Juízo mais rápida e diagnóstico detalhado no XLSX.


Versão 1.4.9: seleção do juiz restrita à lista do campo, com suporte a formatos antigos de autocomplete e diagnóstico limitado por tempo.


Versão 1.4.10: resultado MINUTADO com dia/mês na interface e no XLSX.


Versão 1.4.11: acompanhamento visual da linha atual em todas as funções, incluindo MINUTADO DD/MM.


Versão 1.4.12: abre o instalador diretamente após baixar e verificar a atualização, sem confirmação final adicional.


Versão 1.4.13: indicador de todas as funções simplificado para Tempo e Média por processo; relatórios completos preservados.


Versão 1.4.14: rótulos curtos de tempo e correção de documento no formato recebido → corrigido, em todas as funções.


Versão 1.4.15: carinha vetorial aprovada nas barras, com tamanhos pequenos próprios; desktop com balança preservado.


Versão 1.4.16: alternativas Alt+S para Salvar e Alt+F para Fechar nas rotinas SAJ, com conferência da janela e preservação de comandos incertos.

### Versão 1.4.17
Limpar da Digitalização com alternativa Alt+L e conferência do campo Processo vazio antes de continuar.

### Versão 1.4.18
Correção da Digitalização iniciada sem o Fluxo e alternativa de reconhecimento da linha pelo CNJ completo antes do F12.

### Versão 1.4.19
Consulta de atualização com duas fontes, maior prazo e diagnóstico de falhas. Metadados de atualização gerados automaticamente em cada compilação.

### Versão 1.4.20
Abertura por F12 sem depender da caixinha e retorno do foco da janela do próprio robô.

### Versão 1.4.21
Abertura dos autos sem exigir leitura numérica após F12; prossegue para a busca de sigilo na árvore.

### Versão 1.4.22
Correção da localização do campo Processo nos autos e alternativa Alt+L se a limpeza por clique não for confirmada.

### Versão 1.4.23
Esperas ajustadas conforme coluna Alterar; gravação da liberação com limite condicional de 15 segundos.

### Versão 1.4.24
Trocas de Digitalização para sigilo e de Autos para Observação fecham a tela diretamente, sem Limpar antes.

### Versão 1.4.25
Cadastro de petições com exibição parcial: controles nativos, atalhos no rodapé cortado e fechamento confirmado antes de F5.

### Versão 1.4.26
Concluído o suporte ao título cortado do cadastro e à localização do carregamento na área visível; preservados os atalhos e a conferência de fechamento da 1.4.25.
