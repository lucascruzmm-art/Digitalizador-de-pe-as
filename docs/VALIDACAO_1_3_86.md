# Versão 1.3.86

O log da 1.3.85 continua falhando na abertura/confirmacão dos autos, antes de pesquisar sigilo ou liberar peças. A imagem mostra os autos abertos, CNJ no cabeçalho, árvore sem a raiz visível e ausência de painel de peças aguardando liberação. A falta de peças a liberar é resultado normal e não deve impedir a pesquisa de sigilo pela rolagem.

A leitura visual anterior exigia um único rótulo Processo reconhecido pelo OCR. Quando esse rótulo pequeno falha ou há ambiguidade, o reconhecimento agora pode usar o CNJ completo exato em segmentos na faixa do cabeçalho, com título/contexto de autos já reconhecido. Não usa apenas um número encontrado no PDF ou na árvore nesse recurso alternativo. A confirmação de janela/contêiner após a prova visual permanece exigida.

Acrescenta diagnóstico no histórico: quantidade de títulos/campos numéricos nativos e texto OCR da faixa do cabeçalho quando não confirmado. O log anterior não informava esses valores e não permite afirmar qual texto o OCR leu na instalação real. As leituras/capturas privadas não são publicadas no GitHub.

Passaram 47 scripts de regressão. O teste novo usa linhas OCR simuladas com posições baseadas no layout enviado e rótulo mal reconhecido, confere CNJ do cabeçalho, rejeita divergência e número presente apenas no documento/árvore nesse caminho alternativo. O fluxo combinado simulado encontra sigilo após a rolagem, executa petição/decisão e conclui normalmente sem peças aguardando liberação. Não foi executado o SAJ real nem OCR diretamente sobre a imagem do usuário; validação do usuário pendente.

Não modifica o tratamento de sigilo, a seleção de peças, Alt+L, regras financeiras, históricos ou relatórios XLSX. Referência aprovada 1.3.83 mantida.
