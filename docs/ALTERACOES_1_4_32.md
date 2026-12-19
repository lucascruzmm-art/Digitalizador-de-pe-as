# Robô Sisbajud 1.4.32

Correção para a conferência de petições cujo protocolo aparece na tela, mas não tem texto acessível pelos controles do Windows nem área calibrada reconhecida.

- Mantidas a navegação existente e a sequência de desmarcar Sigilo externo, salvar individualmente e reconferir.
- Alternativa visual usa a imagem do campo nativo de protocolo, sem exigir um rótulo separado. Exige processo confirmado, petição selecionada, campo único acessível e duas leituras estáveis.
- Campo vazio, ambíguo ou inacessível continua pendente. Uma caixa realmente desabilitada não recebe clique.
- Mesma alternativa nos Autos e na Digitalização. Leitura visual calibrada e leitura textual nativa continuam disponíveis.
- Testes incluem protocolo sem texto acessível e clique real para desmarcar/salvar numa janela simulada do Windows. Não substituem validação no SAJ real.
