# Robô Sisbajud TJSP — Integrado — Versão 1.1

Código completo do robô integrado, com os três módulos auxiliares e 55 imagens de calibragem.

## Funções

1. Encerrar pendência de transição de fila.
2. Juntar PDF.
3. Retirar sigilo da Decisão.
4. Liberar peças.
5. Mudar observação.

Permite editar STATUS e Código na tabela e exportar o relatório em Excel ou CSV.

## Atualizações — 01/12/2026

A juntada com código seguido de Enter foi confirmada como funcionando pelo usuário. Essa rotina foi preservada.

Na etapa Mudar observação, a revisão atual amplia a busca da linha para a área de resultados do Fluxo, substitui a comparação quase exata de pixels por comparação dos traços (incluindo os dígitos do rodapé), aguarda duas detecções estáveis e envia apenas um Espaço à linha já selecionada pelo SAJ, sem clique adicional e sem segundo Espaço; aguarda 0,5 segundo após marcar. Continua exigindo linha e rodapé juntos; rodapé antigo sozinho não libera a edição.

A correção de observação passou em testes simulados e ainda aguarda validação no SAJ. O robô avulso de sigilo de petições não está integrado neste conjunto.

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

Sintaxe dos quatro fontes conferida. A juntada com Enter já foi validada pelo usuário no SAJ. A correção da consulta da observação foi testada em simulação: alteração de contraste, rodapé incompleto, linha fora da antiga faixa, estabilidade, um único Espaço sem clique adicional, pausa de 0,5 segundo e bloqueio de rodapé antigo sem linha.

Para repetir o teste, com as bibliotecas instaladas:

```bat
py -3.15 tests/test_consulta_observacao.py
```

O teste usa imagens locais de referência e simula as interações; não abre nem altera processos no SAJ.
