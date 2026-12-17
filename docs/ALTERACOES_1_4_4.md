# Robô Sisbajud — 1.4.4

- **Minutar — Vara/Juízo:** restaura a digitação e a conferência do código fixo **76834**. Os dados que vêm da planilha continuam com preenchimento instantâneo. O restante da rotina permanece com suas conferências, inclusive CNPJ pela raiz.
- **Apagar histórico:** botão comum disponível em todas as funções. Pede uma única confirmação para a função em uso, limpa os registros de execução e libera a lista para uma nova rodada. A limpeza só ocorre sem execução ativa. PDFs e relatórios anteriores são preservados; nas rotinas Sisbajud, a nova rodada usa uma pasta nova para evitar conflitos com arquivos existentes.
- **Processos com zeros ausentes:** quando há exatamente 19 ou 18 dígitos, completa com um ou dois zeros à esquerda. Aplica-se aos leitores e campos de edição de SAJ, Minutar, Consultas e Desdobramento. A interface apresenta o número corrigido. Outros tamanhos e caracteres inválidos continuam sujeitos à validação.
- **Consultas — indicadores:** NOME VALIDADO utiliza o mesmo fundo azul claro e texto azul escuro de COM RELACIONAMENTO. NOME DIVERGENTE utiliza fundo laranja claro e texto laranja escuro, no mesmo formato dos indicadores de relacionamento. Divergência de nome não colore a linha inteira. Somente erros deixam a linha vermelha.
- **Detalhes:** não repete NOME VALIDADO/NOME DIVERGENTE, pois essas informações têm coluna própria. Mantém os dados complementares, como motivos de falha ou informações da certidão.
- **Instalador atualizado:** publicação estável no GitHub permite aviso e download nas instalações que já têm o verificador de atualizações.

Validação: preenchimento da Vara e protocolo/PDF fictícios em Chromium; correção de processos nos leitores; confirmação e limpeza dos históricos com preservação dos arquivos; indicadores e edição/seleção na interface; instalação, reinstalação e preservação de dados em Windows. Nenhuma operação judicial real realizada nos testes.
