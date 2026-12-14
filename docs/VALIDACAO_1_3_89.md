# Versão 1.3.89

A preparação da árvore estava depois da confirmação dos autos. Quando o cabeçalho não era lido corretamente, a rotina nunca chegava ao clique que permitiria expor o número na raiz da árvore.

Após F12 e a espera mínima existente, a rotina aprovada de foco agora é chamada antes da conferência: clica na barra de rolagem disponível ou no número da primeira linha. Volta ao topo para expor o CNJ da raiz, que pode confirmar o processo junto do contexto da Visualização de Autos. Depois da confirmação, permanece a rolagem habitual para localizar peças sigilosas. A ausência de peças aguardando liberação não bloqueia a pesquisa de sigilo.

A âncora inicial serve exclusivamente para foco e rolagem. Confere janela ativa, processo do Windows, visibilidade e obstruções. Restaura a âncora anterior e não marca os autos como confirmados. Ações documentais continuam dependendo da conferência do processo. Na recuperação, se a leitura inicial falhar, pode repetir a preparação e conferir novamente.

## Verificação

- 50 scripts de regressão passaram, incluindo abertura completa simulada com cabeçalho mal lido e CNJ confirmado na raiz depois do foco.
- Controles reais de árvore do Windows em ambiente emulado: clique físico na primeira linha e na barra, sem alterar ordenação.
- Outra aplicação, janela bloqueada, árvore obstruída e ausência do contexto de autos não recebem esse clique.
- Recuperação prepara a árvore e exige nova confirmação antes de prosseguir.
- Históricos preservados. Versão 1.3.83 continua como referência aprovada.

Não houve teste no SAJ real. Esta revisão aguarda validação do usuário.
