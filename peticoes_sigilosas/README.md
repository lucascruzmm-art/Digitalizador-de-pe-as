# Retira sigilo de petição — Beta 14

Beta 14 avulsa aprovada pelo usuário. O integrado 1.2 reutiliza este motor; essa adaptação está em validação no SAJ. O iniciador desta pasta continua abrindo a versão avulsa para testes/calibração.

## Situação

A Beta 14 foi aprovada em 02/12/2026. As notas de validação abaixo registram as revisões anteriores. A integração 1.2 está documentada em [INTEGRACAO.md](INTEGRACAO.md). A extração do fluxo para um método reutilizável e a entrada de teclado injetável preservam o comportamento avulso, sem alterar suas imagens ou JSON.

A Beta 14 trata a pausa de processamento do SAJ após Salvar, observada pelo usuário. Após o clique único, espera no mínimo 3 segundos e exige a janela do cadastro/SAJ principal disponível em duas leituras consecutivas, com limite de 15 segundos. Enquanto houver outra janela do próprio SAJ sobre o cadastro ou ele estiver bloqueado, somente espera: não clica, não fecha a janela e não reabre o cadastro durante essa espera. Só depois confere o salvamento e retoma a lista. Durante a retomada, transições de janela do mesmo SAJ também são aguardadas sem ignorar troca para outro aplicativo. As pausas curtas de conferência/desmarcação permanecem; o salvamento agora tem essa espera específica. Ainda requer validação no SAJ.

A Beta 14 deixa de procurar a árvore por um ponto da tela. Enumera as janelas do mesmo processo SAJ, identifica o cadastro pelo título e encontra sua árvore como controle filho. Após salvar, atualiza a âncora visual se o cadastro mudou de posição. Se o cadastro foi fechado e o SAJ principal está ativo, reabre uma única vez, carrega pela seta e reconfere o CNJ completo antes de retomar pelos códigos da fila original. Não repete Salvar. Outro aplicativo, diálogo bloqueante, cadastro ambíguo ou processo divergente continuam bloqueando comandos. Imagens e JSON de calibração foram preservados. Ainda requer validação no SAJ.

A Beta 14 trata a reconstrução transitória da árvore após salvar. Aguarda até 15 s pela raiz, pelo número completo do mesmo processo e pelo conjunto completo de petições, sem pausa fixa longa nem repetir Salvar. Reencontra o controle e os identificadores a cada tentativa; depois devolve o foco à árvore e retoma pelo código individual. Processo divergente, perda de contexto ou identificação ambígua interrompem. O total e o histórico registram a retirada assim que o salvamento é confirmado, inclusive se a retomada falhar. Os tempos de conferência e as calibrações permanecem iguais. Esta revisão ainda depende de validação no SAJ.

A Beta 14 corrige o prazo compartilhado que podia interromper na primeira petição mesmo com a linha já selecionada. A confirmação é lida após a resposta nativa do SAJ, com prazo próprio. Cada conferência de sigilo recebe seu próprio prazo de 0,5 s; permanece o bloqueio se o Windows realmente não confirmar a linha. Mantém a atualização dos identificadores após salvar, os mesmos arquivos de calibração e as pausas de clique de 0,25 s. Ainda requer validação no SAJ.

A Beta 9 ainda podia parar antes do cadastro ao tentar ler o número dos autos em coordenadas antigas de calibragem. A Beta 10 eliminou essa leitura por posição fixa; a Beta 14 mantém essa correção.

O início agora identifica a janela nativa do SAJ, abre o cadastro e carrega o processo pela seta. Antes de alterar qualquer petição, lê e confere o número CNJ completo na raiz da árvore do cadastro. Se o número divergir do informado ou não puder ser lido por completo, bloqueia as alterações. Não copia nem digita no campo do processo dos autos. A área antiga `autos_processo` deixa de ser obrigatória e não aparece mais na calibragem.

Mantém a navegação por código de cada petição, os nomes repetidos, a retomada após salvar e os tempos rápidos. A raiz também é conferida quando a árvore é relida depois de salvar.

Testes simulados cobrem seleção síncrona de 0,8 s, prazo independente para a leitura do sigilo, bloqueio de caret divergente, retomada de dez petições após salvar e início sem coordenadas, janela de navegador com SAJ no título, múltiplas instâncias, carregamento da raiz e processo divergente. A leitura do CNJ completo também foi conferida em uma árvore SysTreeView32 de teste em Windows/Wine. Ainda falta validar esta revisão no SAJ.

## Tempos mantidos da Beta 8

- Orçamento de conferência de até 0,5 segundo por petição, após a seleção confirmada; o tempo de resposta nativa do SAJ não consome esse prazo. Caixa desabilitada ou não identificada continua sendo uma condição normal sem alteração.
- Pausa após desmarcar Sigilo externo: 0,25 segundo.
- Pausa após clicar em Salvar: 0,25 segundo.
- Pausa após clicar em Fechar: 0,25 segundo.
- Leituras consecutivas compartilham uma captura para conferir protocolo e caixa. Imagens de referência ficam em memória durante a execução.
- Sem pausa automática acumulada do PyAutoGUI; permanecem as pausas explícitas e a parada de emergência.
- Atualiza as referências internas da árvore após salvar e retoma pelo código individual; não reprocessa petições já concluídas.

Após Salvar há ainda a espera mínima de 3 segundos e a confirmação de disponibilidade, limitada a 15 segundos. Esses valores limitam as esperas programadas. Captura de tela, resposta do Windows e carregamento/salvamento do SAJ dependem da máquina e podem acrescentar tempo. A confirmação do salvamento permanece obrigatória; se o SAJ ainda estiver salvando, a rotina aguarda sua conclusão sem clicar novamente. O histórico da tela informa a duração de cada conferência.

Cada item é independente do nome. Nomes repetidos não encerram a navegação nem impedem salvar individualmente.

## Como executar

1. Baixe o repositório completo e extraia o ZIP.
2. Se necessário, execute `instalar_bibliotecas.bat` na raiz do repositório. O iniciador usa Python 3.15 com Tkinter e as bibliotecas listadas no `requirements.txt` da raiz.
3. Entre nesta pasta `peticoes_sigilosas` e execute seu `iniciar.bat`. Use Executar como administrador se necessário para interagir com o SAJ.
4. Informe o número completo do processo e deixe esse processo aberto nos autos do SAJ.
5. Faça a calibragem ou reutilize os arquivos locais das Betas 5 a 10. A janela de calibragem é fechada automaticamente ao iniciar; mantenha os autos do SAJ visíveis.
6. Clique em Iniciar processo e deixe o SAJ em primeiro plano durante os cinco segundos iniciais.

Este robô é independente dos três módulos auxiliares do integrado. Não precisa copiar a pasta `imagens_saj`.

## Calibragem

As oito imagens em `imagens_peticoes` e o arquivo `calibracao_peticoes.json` estão incluídos no GitHub, conforme ZIP enviado pelo usuário em 02/12/2026. Os arquivos foram preservados exatamente como recebidos. São a calibragem da máquina de origem, com suas posições, escala e aparência do SAJ.

Se essa é a mesma máquina/configuração em que a calibragem funcionou, mantenha esses arquivos juntos ao script para reaproveitá-los. Se já possui uma calibragem local diferente, faça uma cópia antes de substituir a pasta pelo ZIP do repositório. Em outra configuração de tela, pode ser necessário recalibrar.

Se for uma instalação nova, use Calibrar. O programa cria as imagens e o JSON localmente. Capture o título e os demais itens pendentes mantendo a janela de cadastro na mesma posição e tamanho durante as capturas.

Imagens: Cadastro; menu Petições Intermediárias e Incidentes Processuais; título do cadastro; seta de retorno ao lado de Processo; Sigilo externo marcado/habilitado; Sigilo externo desmarcado/habilitado; Salvar habilitado; Fechar.

Áreas obrigatórias: interior inteiro do painel esquerdo de petições no cadastro; interior do campo Nº do protocolo com uma petição selecionada. A antiga área do processo nos autos é ignorada na Beta 14; não é necessário capturá-la novamente.

A área da lista é a do **cadastro de petições**, não a árvore Documentos dos autos. A área do protocolo serve para comparar os dados, não para procurar o mesmo número de protocolo em todas as petições.

## Fluxo combinado

1. Ativar a janela do programa SAJ, sem usar coordenadas do campo Processo.
2. Abrir Cadastro → Petições Intermediárias e Incidentes Processuais.
3. Clicar na seta de retorno ao lado de Processo para carregar o processo atual, sem digitar o número no cadastro.
4. Aguardar o cadastro/lista ficar disponível e conferir o CNJ completo na raiz antes de alterar qualquer sigilo, por até 60 segundos.
5. Percorrer cada item da árvore, inclusive petições com nomes iguais, e desmarcar Sigilo externo quando estiver marcado e habilitado.
6. Salvar cada alteração individualmente e conferir o protocolo/estado na própria petição.
7. Caixa desmarcada, desabilitada ou não identificada: seguir sem alteração, sem tratar essa condição como erro.
8. Fechar o cadastro e enviar F5 nos autos ao concluir.

Não usa Ctrl+A. Esta versão não retira o sigilo da Decisão: essa etapa continuará com a rotina própria, depois das petições, quando integrarmos as funções.

## Histórico e testes

O histórico de execução é gerado localmente em `historico_sigilo_peticoes.csv` e não é incluído no GitHub.

Teste simulado da navegação/salvamento:

```bat
py -3.15 peticoes_sigilosas/tests/test_beta5.py
py -3.15 peticoes_sigilosas/tests/test_inicio_beta6.py
py -3.15 peticoes_sigilosas/tests/test_arvore_beta7.py
py -3.15 peticoes_sigilosas/tests/test_tempos_beta8.py
py -3.15 peticoes_sigilosas/tests/test_retomada_beta9.py
```

Execute o comando acima a partir da raiz do repositório. Os testes não executam ações no SAJ. A aprovação final depende de teste real na máquina do usuário.

## Integração futura

Veja [INTEGRACAO.md](INTEGRACAO.md): a rotina usará a mesma linha da planilha e o mesmo processo da execução integrada, sem nova janela ou contagem inicial a cada etapa.
