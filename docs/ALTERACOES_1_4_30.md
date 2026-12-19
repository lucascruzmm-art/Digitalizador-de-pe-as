# Robô Sisbajud 1.4.30

## Retirada de sigilo: janela normal

O teste do cartório encontrou a petição no Cadastro, porém a conferência terminou sem estado identificado, sem enviar o clique para desmarcar. A imagem fornecida mostra protocolo preenchido e caixa marcada numa janela completa.

O motor-base de petições é idêntico ao da versão 1.4.24. A camada adaptativa adicionada para janelas cortadas passou a priorizar leituras nativas e podia devolver estado inconclusivo antes da leitura visual usada pelo procedimento aprovado. A busca rápida do título também podia trocar a âncora calibrada pela borda nativa antes de a busca original ter seu prazo.

Na janela completa e calibrada, a busca do título, a leitura da caixa e a identificação do protocolo voltam a priorizar o procedimento original. A leitura nativa permanece como alternativa, e o tratamento de janela cortada é preservado. O motor-base de selecionar a petição, desmarcar, salvar individualmente e reconferir não foi alterado. Nenhum clique adicional de carregamento foi introduzido.

Quando ainda faltar alguma leitura, o diagnóstico distingue caixa, protocolo e falta de estabilização. Não identificar continua sendo pendência, nunca ausência de sigilo.

## Rolagem no integrado

A criação das colunas por função agora preserva configurações, títulos e larguras das colunas existentes, evitando que Processo, Status e Código sejam reduzidos ao mínimo do controle. As tabelas de SAJ, Consultas, Desdobramento e Minutar conservam as larguras de leitura e possuem barra horizontal com espaço reservado. Tabelas de revisão também recebem a barra; as colunas deixam de encolher automaticamente para esconder o excesso de largura.

Verificação: regressão de uma petição marcada, leitura original prevalecendo sobre rejeição nativa, desmarcação, um salvamento e reconferência; janela cortada; quatro tabelas numa janela pequena, comandos da barra horizontal e resultados individuais. Testes nativos e instalador pelo GitHub Actions. A confirmação no SAJ real do cartório permanece necessária.
