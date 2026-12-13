# Validação da versão 1.3.72

Correção da conferência visual da caixa após selecionar o cabeçalho SubFluxo. Mantém a versão 1.3.65 como referência aprovada e aguarda validação no SAJ real.

## Diagnóstico

O log recebido confirma o envio do primeiro Espaço, seguido de “Mais de uma caixa foi encontrada na área do resultado”. O segundo não foi enviado, pois a conferência levantou esse erro. A imagem mostrou o cabeçalho SubFluxo azul e a caixa do processo ainda desmarcada.

O cenário foi reproduzido por imagem: antes do Espaço, o detector aprovado encontrava somente a caixa da linha. Com o cabeçalho azul, passava a aceitar também o quadrado com “−” de recolher o grupo, classificando-o como caixa marcada. Essa era a segunda candidata que interrompia a execução.

O usuário esclareceu a navegação: quando há cabeçalho de SubFluxo ainda sem foco, o primeiro Espaço o seleciona e o segundo marca a caixa da linha; sem cabeçalho, o primeiro já marca. A quantidade continua sendo decidida pela conferência após cada tecla.

## Correção

- Distingue o traço horizontal/vertical dos ícones +/− da árvore dos traços de marcação da caixa. Não altera o detector aprovado de base; aplica o filtro no observador integrado.
- Depois de confirmar a linha e a contagem única, guarda a posição da caixa da linha durante a seleção. As leituras após cada Espaço acompanham esse alvo, em vez de voltar a escolher entre todos os quadrados da grade.
- Remove essa referência ao concluir ou falhar, e antes de preparar outra consulta. Não reutiliza a posição de um processo anterior.
- Se a caixa desaparecer/mudar, não troca para outra linha. Mais de uma caixa real antes da seleção continua sendo ambiguidade; não escolhe a primeira.
- Conserva a sequência de um Espaço, conferência e segundo somente se necessário. Mantém a conferência da marcação antes de Limpar/Editar e o recurso existente de um único clique após duas tentativas desmarcadas.

## Testes

Passaram 11 testes visuais específicos, usando o detector real sobre imagens: reprodução do erro antigo, mais/menos do SubFluxo azul, escalas de 100%, 125%, 150% e 200%, marcação real, referências aprovadas de marcado/desmarcado, alvo fixo, desaparecimento, dois alvos reais e execução com um/dois Espaços. Também passaram os 36 scripts de regressão SAJ, incluindo os testes de foco, consulta, continuidade, controles e observação.

No Windows emulado, um processo separado criou um frame MDI e uma grade desenhada, como uma lista sem checkbox nativo. O teste usou captura real da tela, o detector visual real e teclas reais, sem substituir a leitura do estado por uma variável ou mensagem BM_GETCHECK. O detector antigo encontrou duas candidatas na captura do cabeçalho azul; o corrigido identificou a caixa da linha.

A matriz verificou: sem SubFluxo (um Espaço), com SubFluxo a selecionar (dois), cabeçalho já ativo (um quando suficiente), caixa já marcada (zero), desaparecimento sem segunda tecla e recurso de clique após duas tentativas sem marcação. O fluxo esperado com/sem SubFluxo não precisou do clique de recuperação.

Os ensaios usam dados fictícios. Não foi alterado processo no SAJ real; o funcionamento efetivo nessa instalação ainda precisa ser conferido pelo usuário. Capturas de testes e diagnósticos do usuário ficam fora da publicação.

## Preservação

Relacionamento, nomes das certidões, desbloqueio, transferência, motores aprovados de base, históricos e checkpoints permanecem. Os arquivos dos motores Sisbajud e os três motores SAJ de base foram conservados em bytes em relação à 1.3.71. A checagem de foco e a espera durante carregamento da 1.3.71 foram mantidas.
