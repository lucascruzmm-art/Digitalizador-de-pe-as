# Robô Sisbajud — 1.4.11

Todas as funções passam a acompanhar visualmente o processo atual: a tabela rola até a linha, seleciona e destaca o processo em execução. Abrange Consultas (Relacionamento/Conferir nome), Minutar, Desdobramento e todas as rotinas SAJ. Linhas do mesmo processo em tabelas agrupadas são selecionadas em conjunto.

O acompanhamento usa a fila de execução já existente, sem modificar seus alvos. Não toma foco do SAJ ou do navegador e preserva a seleção por Ctrl/Shift antes da execução. Ao pausar, o destaque permanece; ao retomar, o acompanhamento volta ao processo atual.

Inclui a atualização 1.4.10: resultado MINUTADO DD/MM na interface e no XLSX, com data preservada do protocolo. O ícone permanece inalterado.

Validação com Treeview real no Windows nos quatro modos, rolagem para linha fora da área visível, transição de processo, pausa/retomada, fila preservada e foco de teclado mantido. Regressões de interface/automação e teste do instalador. Nenhuma operação judicial real nos testes.
