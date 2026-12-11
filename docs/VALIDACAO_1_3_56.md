# Validação local — versão 1.3.56

## Evidência e correção do campo

Os dois diagnósticos recebidos da 1.3.55 mostram que a janela já era reconhecida. Um erro foi Agência para depósito não permaneceu em 1897; o outro foi Confirmar dados para depósito permanece desabilitado. A estrutura contém o rótulo dentro de mat-form-field; o formulário/campo continuava ng-pristine e ng-invalid. Os inputs e seus valores/atributos foram removidos pela sanitização existente, portanto não é possível afirmar qual diretiva/evento do Angular causou a perda do valor.

A revisão aproxima o preenchimento do fluxo manual: encontra o input no mesmo mat-form-field do rótulo, clica com verificação de estabilidade, limpa pelo teclado sem Ctrl+A e digita os quatro números com eventos completos de tecla. Confere estabilidade do valor antes e após Tab. Faz no máximo duas tentativas de preenchimento, sem repetir confirmação financeira. Campos diretos anteriores e select nativo continuam suportados. Um campo editável já mostrando 1897 também recebe os eventos de teclado para atualizar o modelo; somente leitura é apenas conferido.

Falhas registram estado do campo de agência, tipo/ID/limite/valor/classes e fases do preenchimento no diagnóstico local. Não captura o valor de campo de senha. A confirmação do depósito, o diário antes dela, a espera de Protocolar, a proteção contra repetir Salvar e o fluxo posterior de recibo permanecem da 1.3.55.

## Histórico removível solicitado pelo usuário

O usuário informou que cancelou todos os desbloqueios para reutilizar a planilha e pediu um arquivo de histórico que pudesse excluir. Na interface integrada, sem caminho explícito de estado, a fonte de controle passa a ser HISTORICO_DESDOBRAMENTO.json na raiz da pasta de resultados. Não importa o antigo ordens.json do perfil nesta rodada autorizada. Arquivos antigos não são apagados automaticamente.

A trava global do perfil continua protegendo a execução; há também trava da pasta de resultados. Escrita do histórico continua atômica com fsync. O arquivo é criado antes da consulta/ações. Arquivo corrompido ou não gravável interrompe em vez de ser descartado silenciosamente. O argumento de estado explícito das integrações/testes mantém o comportamento anterior.

Com o robô parado, excluir apenas o histórico e usar Iniciar lote faz uma nova consulta e execução dos mesmos processos conforme elegibilidade e comandos atuais do site. PDFs, Execucao_NNN e cadastro de juízes não são apagados. Mantendo o histórico, continuam funcionando recuperação de recibos e proteção de tentativas incertas. A exclusão intencional começa uma rodada nova e não deve ser confundida com retomar o lote em memória.

## Validação

26 cenários distintos aprovados:

- 10 métodos de campo/teclado e histórico: rejeição do preenchimento direto, teclado alimentando o modelo, IDs inconsistentes, escopo dentro de modal Material, valor visível com modelo ainda inválido, perda no primeiro blur com repetição limitada, diagnóstico de limite de campo, transferência completa, exclusão do histórico seguida de novo desbloqueio, legado oculto não interferindo e arquivo atual corrompido. Alguns métodos verificam mais de um aspecto do mesmo fluxo.
- 10 regressões de agência/depósito: confirmações, retomadas, prova de outra ordem, divergência, erro de resposta, registro antes do clique e preservação do recibo.
- Cinco regressões de campos diretos e modal anterior.
- Uma regressão de desbloqueio aprovado com protocolizado por e nome nativo.

A suíte nova tem 10 métodos: seis de campo, um de fluxo e três de histórico. Uma fixture de fluxo inicialmente tinha aspas inválidas no JavaScript; foi corrigida e o caso repetido. A localização Material foi conferida dentro do modal com IDs inconsistentes.

Os dois HTMLs privados recebidos foram reproduzidos localmente com rede bloqueada. Como os inputs reais não estão nos arquivos sanitizados, foram inseridos controles fictícios na posição estrutural do campo para verificar sua localização e eventos de teclado. Isso valida estrutura e tratamento, não o comportamento do Angular real. Nenhum diagnóstico privado foi publicado.

Não houve emissão de ordens nem acesso à sessão real. A transferência ainda aguarda validação do usuário. Os módulos de reconhecimento de juiz, operações de desbloqueio/protocolo, motor avulso Resultado, relacionamento, SAJ e interface foram preservados fora dos pontos de versão, histórico e depósito descritos. Compilação, hashes e ZIP verificados antes da publicação.
