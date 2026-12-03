# Referência estável — Integrado 1.3.17

Em 03/12/2026, o usuário aprovou a versão atual 1.3.17 e a considerou a melhor até agora. Código aprovado: `b5e9b99808a2581a9fbd7621c9af72fc8f3ffb18`. Esta passa a ser a referência estável, sem alterações no código ou nas calibrações. As aprovações anteriores abaixo são históricas. A aprovação não amplia automaticamente o escopo para combinações ainda não testadas.

# Aprovação vigente — Integrado 1.3.16

Em 03/12/2026, o usuário confirmou o funcionamento e aprovou a versão 1.3.16. Código de referência: `d5042d60d5b97ec3b7a48996d6ae971f92429879`. A alternativa da decisão pelo menu lateral, distinguindo cadeado ativo do cinza, integra a versão aprovada. Código e calibrações foram preservados. A aprovação cobre o fluxo testado e não homologa automaticamente combinações de funções ainda não executadas. As aprovações e pendências descritas abaixo são o histórico anterior.

## Integrado 1.3.9 — mudança pendente de validação

A etapa de sigilo agora tem como pré-condição o grupo Peças sigilosas existir ao fim da árvore. Ausência confirmada dispensa Cadastro/cadeado e segue outras ações; presença mantém a sequência aprovada de 1.3.8. Durante o Cadastro, o adaptador integrado fecha somente a janela identificada como Pendências e Prazos do Processo do mesmo SAJ, enviando Enter, sem marcar pendências. O motor avulso não foi alterado. A aprovação de 1.3.8 abaixo permanece como referência; não se estende automaticamente à 1.3.9.

# Aprovação vigente — Integrado 1.3.8

Em 03/12/2026, o usuário aprovou no SAJ a execução conjunta de **Retirar sigilo/Petição + Retirar sigilo/Decisão**, e definiu 1.3.8 como a versão mais recente aprovada. Código: `0eb13f9902f13225c1ccb324f69b81c1ceb37a9f`. Cadastro → conferência/retirada das petições → fechar → autos/F5 → decisão pelo cadeado → Remover sigilo. A cor azul não é condição obrigatória; a versão 1.3.8 identifica o alvo e confirma o cadeado ativo.

A execução de todas as funções e demais combinações entre duas ou mais funções continua pendente de teste. Esta aprovação cobre especificamente a dupla Petição + Decisão. As notas abaixo são históricas e não ampliam essa aprovação.

## Sequência vigente a partir do Integrado 1.3.6

Com Petição marcada, conferir sempre o Cadastro, sem pré-filtro por OCR da árvore. Fechar o cadastro, reativar os autos, enviar F5 uma vez e aguardar a árvore ficar pronta. Com Decisão marcada, executar a rotina visual aprovada: decisão dentro de Peças sigilosas, clique direcionado, cadeado ativo, Remover sigilo. Nenhuma leitura OCR negativa pode pular essa rotina. As opções Petição e Decisão continuam independentes. As descrições históricas de pré-filtro abaixo foram substituídas por esta sequência.

# Integração de Retirar sigilo/Petição — versão 1.3.2

A Beta 14 avulsa foi aprovada pelo usuário. A adaptação ao integrado está implementada e aguarda validação no SAJ.

## Escopo do grupo 1.3.2

A captura visual começa no grupo Peças sigilosas, excluindo documentos liberados acima dele. Usa posições por palavra e recuo para distinguir filhos de páginas descendentes; descarta prefixos de ícones reconhecidos como letras. Somente decisão e páginas dispensam o cadastro e continuam para a decisão. A presença de outra peça filha continua acionando a rotina aprovada. O campo Processo pode estar somente leitura com um processo aberto; sua localização confirma a página de origem e aguarda o prazo após F5. A revisão ainda está em validação no SAJ.

## Confirmação dos autos 1.3.1

Pesquisa e abertura com F12 foram validadas pelo usuário. A revisão 1.3.1 corrige a confirmação que impedia a etapa seguinte: se título nativo/rótulo PNG não coincidirem, lê a página visível e o CNJ completo por OCR local, identifica seu contêiner pelo campo real e guarda o rótulo relativo para as demais linhas. Não repete a pesquisa/F12 e não altera a Beta 14. A nova confirmação ainda está em validação no SAJ.

## Navegação 1.3

A primeira consulta dos autos usa Fluxo → Pesquisar → Alt+C → F12. A mesma Visualização de Autos permanece aberta para as outras linhas: Limpar → próximo número → Tab. F12 não é repetido por linha. Digitalização é exclusiva para juntada de PDF; havendo ações seguintes, volta aos autos do mesmo processo antes de conferir petições/decisão/liberação. Mudar observação mantém seu fluxo aprovado de pesquisa e edição; a página dos autos é conservada em segundo plano. O F5 após fechar Cadastro é enviado nos autos, e não na Digitalização. A navegação ainda aguarda validação no SAJ.

## Entrada e sequência

A mesma linha da planilha fornece Processo para todas as funções. O integrado carrega o número nos autos (consulta inicial pelo Fluxo/F12) e usa a Digitalização somente para PDF; executa, quando marcadas: Encerrar pendência/Transição → Juntar PDF → Petições → Decisão → Liberar peças → Mudar observação. Só então segue à próxima linha. Petição e Decisão são escolhas independentes. Desdobrar e Encerrar pendência/Todas permanecem indisponíveis.

## Verificação antes de abrir Cadastro

O integrado lê nativamente o grupo Peças sigilosas da árvore superior de documentos, incluindo filhos fora da área visível e nomes repetidos. Ausência do grupo ou apenas decisões dispensa Cadastro. Outros documentos sigilosos acionam a rotina de petições. Não confunde páginas descendentes de uma decisão com outra petição. Árvore vazia/ilegível ou CNJ divergente bloqueiam a verificação, sem assumir que não há sigilo.

A revisão 1.2.1 também reconhece árvores personalizadas entregues como HwndWrapper genérico e expande Peças sigilosas mesmo quando os filhos já estão acessíveis. A correção foi exercitada com uma classe de janela personalizada real sob Windows/Wine.

Na revisão 1.2.2, TVirtualStringTree tem leitura visual por OCR local do Windows. O grupo é clicado e expandido; páginas descendentes não são tratadas como petições. A captura temporária é local e removida. Falhas de leitura interrompem o lote nesse processo, sem serem interpretadas como ausência de sigilo e sem avançar à próxima linha. A busca inicial de Pendências e Prazos é de 2 segundos; o tratamento da janela encontrada continua normalmente. A leitura WinRT ainda requer validação no Windows do usuário.

Na revisão 1.2.3, o fechamento do cadastro é seguido da reativação da Digitalização, clique na raiz/número do processo, F5 único, espera mínima de 3 s e confirmação de estabilidade da árvore. O grupo é reconferido após essa atualização; decisão ausente dispensa sua remoção. O usuário validou a entrada no cadastro, as retiradas, o salvamento e o fechamento; a atualização e a passagem para a decisão ainda estão em validação no SAJ.

## Execução aprovada

O motor recebe o registro atual, a parada e o teclado protegido do integrado. Não abre o formulário avulso nem repete os cinco segundos iniciais. Abre Cadastro, carrega pela seta e confere o CNJ completo na raiz. Confere todas as petições individualmente; somente desmarca Sigilo externo quando marcado e habilitado. Salva cada alteração, aguarda pelo menos 3 segundos e a liberação da janela do SAJ. Retoma pelo código de cada petição, fecha e envia F5 uma vez. O integrado confirma o retorno à Visualização de Autos antes de continuar.

As pausas da etapa são locais às chamadas de entrada: a integração não muda pg.PAUSE das demais funções. Não usa Ctrl+A. As imagens e o JSON continuam na pasta peticoes_sigilosas; Calibrar imagens oferece acesso à calibração sem iniciar o robô avulso.

## Histórico e interrupção

Cada petição é registrada no histórico do integrado com o número do processo, a identidade individual e o resultado. O resumo informa conferidas, retiradas salvas e estados não identificados; não declara reconferência quando a caixa não é reconhecida. Falhas incluem esses totais. Se ocorrer falha com o cadastro em uso, o lote interrompe para conferência, sem repetir a juntada concluída nem passar à próxima linha sobre uma janela pendente. Após conferir o SAJ, selecione apenas as funções que ainda precisam ser executadas.

## Validação

Testes simulam decisões isoladas, petições repetidas, páginas descendentes, duas linhas em sequência, opções independentes, histórico, parada, falha após salvamento e ausência de alteração global de pausas. A leitura nativa do grupo foi testada em SysTreeView32 real sob Windows/Wine. A interface também foi conferida no runtime Windows. Estes testes não acessam processos reais no SAJ.

Próximo teste no SAJ: uma linha com Petição marcada; depois Petição + Decisão e as demais ações; por fim um pequeno lote com processos contendo apenas decisão e outros contendo petições sigilosas.
