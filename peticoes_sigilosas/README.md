# Retira sigilo de petição — Beta 7

Robô avulso em desenvolvimento. Será incorporado como função do robô integrado após validação. Não altera o funcionamento do integrado.

## Situação

A Beta 6 conseguiu conferir os autos, abrir o cadastro e carregar a lista, mas parou durante o inventário das petições, antes de verificar o sigilo. O usuário confirmou que nomes repetidos são normais e que cada petição pode ter um estado de sigilo diferente.

A Beta 7 trata cada item separadamente. Quando a árvore do Windows está acessível, enumera e seleciona os itens pelos identificadores internos, sem usar o nome como chave. No modo visual, considera a posição da linha e aguarda o avanço estabilizar; não exige nomes únicos nem compara a imagem inteira da lista para reconhecer o fim. A leitura visual também passa a considerar texto azul-escuro na seleção.

São preservados a ativação do SAJ, a conferência do processo e o salvamento individual de cada retirada de sigilo. Esta revisão passou em testes simulados com três petições de mesmo nome, duas sigilosas, e ainda aguarda validação no SAJ.

## Como executar

1. Baixe o repositório completo e extraia o ZIP.
2. Se necessário, execute `instalar_bibliotecas.bat` na raiz do repositório. O iniciador usa Python 3.15 com Tkinter e as bibliotecas listadas no `requirements.txt` da raiz.
3. Entre nesta pasta `peticoes_sigilosas` e execute seu `iniciar.bat`. Use Executar como administrador se necessário para interagir com o SAJ.
4. Informe o número completo do processo e deixe esse processo aberto nos autos do SAJ.
5. Faça a calibragem ou reutilize os arquivos locais das Betas 5, 6 ou 7. A janela de calibragem é fechada automaticamente ao iniciar; mantenha os autos do SAJ visíveis.
6. Clique em Iniciar processo e deixe o SAJ em primeiro plano durante os cinco segundos iniciais.

Este robô é independente dos três módulos auxiliares do integrado. Não precisa copiar a pasta `imagens_saj`.

## Calibragem

As imagens e coordenadas de calibragem desta janela foram capturadas na máquina do usuário e não foram enviadas ao chat. Por isso, o repositório contém a pasta de destino, mas não inventa imagens nem coordenadas.

Se você já tem sua pasta `imagens_peticoes` e o arquivo `calibracao_peticoes.json`, mantenha ambos ao lado do script desta pasta. Não substitua suas calibragens por uma pasta vazia.

Se for uma instalação nova, use Calibrar. O programa cria as imagens e o JSON localmente. Capture o título e os demais itens pendentes mantendo a janela de cadastro na mesma posição e tamanho durante as capturas.

Imagens: Cadastro; menu Petições Intermediárias e Incidentes Processuais; título do cadastro; seta de retorno ao lado de Processo; Sigilo externo marcado/habilitado; Sigilo externo desmarcado/habilitado; Salvar habilitado; Fechar.

Áreas: primeiro campo do processo nos autos; interior inteiro do painel esquerdo de petições no cadastro; interior do campo Nº do protocolo com uma petição selecionada.

A área da lista é a do **cadastro de petições**, não a árvore Documentos dos autos. A área do protocolo serve para comparar os dados, não para procurar o mesmo número de protocolo em todas as petições.

## Fluxo combinado

1. Ativar o SAJ e conferir o processo já aberto nos autos, preferencialmente por leitura direta do campo.
2. Abrir Cadastro → Petições Intermediárias e Incidentes Processuais.
3. Clicar na seta de retorno ao lado de Processo para carregar o processo atual, sem digitar o número no cadastro.
4. Aguardar o cadastro/lista ficar disponível por até 60 segundos.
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
```

Execute o comando acima a partir da raiz do repositório. Os testes não executam ações no SAJ. A aprovação final depende de teste real na máquina do usuário.
