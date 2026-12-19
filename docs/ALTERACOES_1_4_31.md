# Robô Sisbajud 1.4.31

O log do cartório confirmou que a conferência estava reconhecendo a caixa, mas não o protocolo: “protocolo da petição não identificado”. O mesmo comportamento foi observado pelos Autos e pela Digitalização, portanto o problema pertence à leitura compartilhada do Cadastro.

A leitura nativa existente dependia de enumerar o rótulo Nº do protocolo. Em controles Delphi, o rótulo pode ser desenhado sem possuir HWND, embora o campo e seu valor estejam visíveis. Foi adicionada uma alternativa que lê o valor do próprio campo no painel superior de dados da petição, reconhecendo o formato alfanumérico de protocolo do TJSP. A alternativa exige processo já confirmado, janela do Cadastro conhecida e um único valor distinto na região esperada. Campos de outra região, número CNJ, datas e protocolos ambíguos não autorizam alteração.

A seleção da petição, o clique de desmarcação, o salvamento individual e a reconferência foram preservados. Não foram acrescentados cliques de carregamento nem exigências numéricas na abertura por F12. A leitura original e as alternativas de janela cortada permanecem disponíveis.

O título da janela, o botão de versão, o log e a consulta do atualizador passam a usar VERSAO.json como origem única. Isso corrige os rótulos fixos 1.4.26 que ainda apareciam embora o código executado fosse 1.4.30.

Verificação: protocolo sem rótulo nativo nos dois contextos, controles sobrepostos com o mesmo valor, recusa de valores distintos e campos fora do painel. Simulação Windows com Edit real sem HWND de rótulo, desmarcação por clique, um salvamento e reconferência. Demais testes e instalador pelo GitHub Actions; confirmação no SAJ real permanece necessária.
