# Robô Sisbajud TJSP — Integrado — Versão 1.1

Código completo do robô integrado, com os três módulos auxiliares e 55 imagens de calibragem.

## Ações da interface

1. **Desdobrar ordem de bloqueio** — opção preparada para desenvolvimento posterior.
2. **Encerrar pendência** — subseções **Transição de Fila** e **Todas**.
3. **Juntar PDF**.
4. **Retirar sigilo** — subseções **Petição** e **Decisão**.
5. **Liberar peças**.
6. **Mudar observação**.

Encerrar pendência e Retirar sigilo são títulos, sem caixas de seleção. Somente seus filhos possuem caixas: Transição de Fila/Todas e Petição/Decisão. Cada filho é selecionado individualmente.

Desdobrar ordem de bloqueio, Retirar sigilo/Petição e Encerrar pendência/Todas estão identificados como **em preparação**. Podem ser selecionados na interface, mas Conferir/Iniciar informa que ainda não possuem execução disponível no integrado. Não são substituídos silenciosamente pela rotina da Decisão ou da Transição de Fila. Para executar as rotinas existentes, selecione somente as opções disponíveis.

O robô de petições segue separado na pasta `peticoes_sigilosas`, em validação antes de sua incorporação. A opção Todas de encerramento e a função Desdobrar serão implementadas posteriormente.

A interface mantém a edição de STATUS e Código na tabela e a exportação de relatório em Excel ou CSV.

## Interface SAJ moderno — 02/12/2026

A interface usa o azul institucional do SAJ, painéis brancos, fundo cinza-azulado e fonte Segoe UI. As seis etapas recebem marcadores numéricos e os filhos ficam recuados sob seus títulos, sem caixas nos títulos Encerrar pendência e Retirar sigilo.

Arquivos ficam em uma seção própria da lateral. As opções ainda não implementadas recebem a indicação Em breve no próprio item. Iniciar lote é a ação principal; executar apenas o selecionado, parar e exportar permanecem na barra inferior. As barras de rolagem da tabela aparecem somente quando necessárias.

A lateral foi conferida sem rolagem em janelas 1280×700, 1366×720 e 1366×768. A execução continua igual: esta revisão altera somente a interface do arquivo `robosisbajud_integrado_5func_v1.PY`. Nenhuma rotina de automação, módulo auxiliar ou calibragem foi modificada.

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

O rodapé continua sendo conferido junto com a linha. A correção da conferência do texto/salvamento passou em testes simulados e ainda aguarda validação no SAJ. O robô avulso de sigilo de petições não está integrado neste conjunto.

## Executar no Windows

1. Em **Code → Download ZIP**, baixe e extraia todos os arquivos em uma pasta local gravável.
2. Instale Python 3.15 de 64 bits com Tkinter, pip e o comando `py` disponíveis. Esse é o Python utilizado na máquina de origem; a instalação de dependências em outras máquinas ainda precisa ser conferida.
3. Execute `instalar_bibliotecas.bat` uma vez, com internet. Se já possui as bibliotecas, pode manter sua instalação atual.
4. Execute `iniciar.bat`. Utilize **Executar como administrador** quando necessário para interagir com o SAJ.
5. Selecione a planilha e, para juntada, a pasta de PDFs. Confira as linhas e as ações antes de iniciar.
6. Ao iniciar, deixe o SAJ em primeiro plano durante a contagem de cinco segundos.

Este repositório contém os fontes e a lista de dependências. O Python e as bibliotecas não estão embutidos: este conjunto não é o pacote portátil independente de instalação.

## Arquivos que devem ficar juntos

- `robosisbajud_integrado_5func_v1.PY`: iniciar o integrado por este arquivo, usando o BAT.
- `robo_sisbajud_v9.py`: módulo auxiliar da digitalização.
- `robo_observacao_v12.py`: módulo auxiliar de observação.
- `robo_transicao_fila_v1.py`: módulo auxiliar de transição de fila.
- `imagens_saj/`: imagens usadas para reconhecer a interface.
- `iniciar.bat`: iniciador.
- `requirements.txt` e `instalar_bibliotecas.bat`: instalação das bibliotecas.
- `VERSAO.json` e `SHA256SUMS.txt`: identificação e conferência dos arquivos.

O integrado adapta em memória os atalhos dos módulos auxiliares e bloqueia Ctrl+A. Inicie pelo integrado para utilizar essa proteção.

## Calibragem e histórico

As imagens fornecidas são as calibragens recebidas da versão integrada. Diferenças de escala do Windows, resolução, tema ou aparência do SAJ podem exigir nova calibragem pelo botão **Calibrar imagens**.

Ao atualizar uma instalação existente, preserve seu `historico_saj_beta.csv` e, se houver, `historico_saj.csv`: eles fazem parte do controle local de execuções. Planilhas, PDFs, relatórios e históricos de processos não estão incluídos neste repositório.

## Verificação

Sintaxe dos quatro fontes conferida. A juntada com Enter já foi validada pelo usuário no SAJ. A revisão da seleção foi testada com imagens sintéticas de caixas marcadas/desmarcadas sobre fundo branco/azul, contagem dos Espaços, intervalo de 0,5 segundo, clique de recuperação, confirmação da marcação, coordenadas da região e bloqueio de rodapé sem resultado.

Para repetir o teste, com as bibliotecas instaladas:

```bat
py -3.15 tests/test_consulta_observacao.py
py -3.15 tests/test_texto_observacao.py
py -3.15 tests/test_interface_acoes.py
```

Os testes simulam as interações; não abrem nem alteram processos no SAJ. O teste do texto cobre leitura direta sem Ctrl+C, STATUS completo com acentos/múltiplas linhas, alternativa Ctrl+Insert, avanço para Salvar/Fechar/Nova pesquisa e bloqueio de texto truncado.

## Robô avulso de sigilo de petições

A [pasta `peticoes_sigilosas`](peticoes_sigilosas/) contém a Beta 12 avulsa e suas instruções. Está em validação para futura integração; ainda não é uma das funções do integrado.

O fluxo da Beta 7 de petições foi validado pelo usuário; a velocidade da Beta 8 melhorou no teste do usuário; a Beta 12 aguarda a reconstrução da árvore após salvar, mantém os prazos independentes de seleção/conferência e registra a retirada salva antes de retomar a lista; aguarda validação no SAJ. A integração prevista usa a mesma planilha e o mesmo processo: [detalhes](peticoes_sigilosas/INTEGRACAO.md).
