# Robô Sisbajud TJSP — Integrado — Versão 1.1

Código completo do robô integrado, com os três módulos auxiliares e 55 imagens de calibragem.

## Funções

1. Encerrar pendência de transição de fila.
2. Juntar PDF.
3. Retirar sigilo da Decisão.
4. Liberar peças.
5. Mudar observação.

Permite editar STATUS e Código na tabela e exportar o relatório em Excel ou CSV.

## Última alteração — 01/12/2026

Na juntada, localiza a célula Código uma vez, substitui seu conteúdo sem Ctrl+A, cola o código e envia Enter. Não depende de copiar o conteúdo da grade para confirmar o avanço. Verifica a janela antes dos comandos e aguarda o importador antes de informar o PDF.

Esta correção foi testada em simulação e ainda aguarda validação no SAJ. Não é uma nova versão aprovada. O robô avulso de sigilo de petições não está integrado neste conjunto.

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

Sintaxe dos quatro fontes conferida. A sequência de colagem/Enter foi verificada em simulação, incluindo bloqueio quando a janela muda e preservação do conteúdo anterior da área de transferência. Não houve execução desta revisão no SAJ neste ambiente.
