# Versão 1.3.87

O novo diagnóstico mostra título Visualização de Autos reconhecido e a linha do cabeçalho lida como primeiro campo de 13 dígitos, um 1 extra, foro de 7 dígitos e apenso. A concatenação da linha inclui o traço vertical reconhecido como 1 e deixa de corresponder aos 20 dígitos esperados. Essa é a divergência concreta revelada pelo log; não é ausência de peças aguardando liberação.

A leitura visual passa a comparar primeiro campo e foro separadamente, exigindo exatamente 13+7 dígitos, alinhamento, proximidade e posição na faixa do cabeçalho. Entre os campos só admite os glifos 1/I/l/barra com largura estreita compatível com um separador. Não remove dígitos de dentro dos campos nem aceita número/foro divergentes. Apenso à direita não integra o CNJ. Mantém reconhecimento do título/contexto e a validação posterior do contêiner/janela.

O teste reproduz a estrutura textual diagnosticada usando números fictícios, incluindo borda 1 e apenso 100000. Confirma o cabeçalho e executa o método real de abertura com F12, OCR simulado e contêiner Win32 simulado, saindo após a espera inicial sem timeout nem novo F12. Rejeita número/foro divergentes, extra 7, 1 largo e campos distantes. Passaram 48 scripts de regressão. Não houve operação no SAJ real; validação do usuário pendente.

Históricos, relatórios XLSX, tratamento de ausência de peças a liberar e busca de sigilo por rolagem preservados. Referência aprovada 1.3.83 mantida.
