# Versão 1.3.76 — avisos compactos

A 1.3.75 foi aprovada pelo usuário e passa a ser a referência estável. Esta revisão altera apenas a apresentação das novas janelas de controle: Lote concluído, Lista encerrada, SAJ indisponível, Parada de emergência e Continuar execução. O componente é compartilhado pelos modos SAJ, relacionamento e desdobramento.

Cabeçalho azul SAJ, corpo branco, texto cinza azulado, rodapé discreto e botão principal destacado. O tamanho acompanha o conteúdo, sem o mínimo anterior de 640 pixels nem margens artificiais adicionais. O ensaio Tk mediu 428 × 190 para conclusão e larguras entre 404 e 458 nos cinco cenários. As dimensões variam com a escala e fontes do Windows.

Preserva textos, callbacks, fechamento pelo X, bloqueio da janela de origem, sobreposição, foco e centralização já existentes. Motores, regras financeiras, recuperação do editor, históricos e demais operações permanecem em bytes iguais à 1.3.75. A alteração no arquivo principal é apenas o número da versão.

Validação: ensaio Tk das cinco janelas com dimensões, botões e fechamento; 13 testes dos controles de execução. Ensaio de interface Windows nos três modos verifica pausa/continuação, emergência, repetir ou seguir ao próximo, e conclusão sobreposta. A aparência desta revisão aguarda validação do usuário.
