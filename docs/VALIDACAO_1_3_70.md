# Validação da versão 1.3.70

Correção do fluxo de consulta do SAJ e padronização do nome das certidões de relacionamento, solicitadas pelo usuário. Mantém a 1.3.65 como referência aprovada; a revisão atual aguarda validação nos sistemas reais.

## Consulta e alteração de observação

O log recebido mostra linha reconhecida, rodapé não reconhecido e, na recuperação, mais de um alvo Nova pesquisa. O rodapé dependia da imagem exata “Mostrando 1 de 1” em uma faixa inferior fixa. Nova pesquisa era procurado por imagem na tela inteira. O novo adaptador integrado consulta controles da janela ativa e conserva o fluxo de seleção, limpeza, edição, conferência do texto e salvamento do motor aprovado.

- Rodapé: lê o texto nativo do Windows; usa imagem como alternativa e OCR local do Windows quando os controles não expõem o texto. A busca abrange a largura da janela abaixo da linha reconhecida, sem o corte fixo de 65% da altura.
- A contagem precisa ser completa e única. No recurso por imagem, confere também a margem à direita para não aceitar “1 de 1” recortado do começo de “1 de 10”. Não aceita “1 de 10”, “1 de 2”, “0 de 0”, texto incompleto, múltiplos rodapés conflitantes ou rodapé sem linha do resultado. Campos editáveis não comprovam a contagem. A caixa continua sendo conferida após Espaço/clique, antes de Limpar/Editar.
- Nova pesquisa: usa o botão nativo habilitado da janela ativa do SAJ. Quando há duplicatas, considera o painel Pesquisar reconhecido. O recurso visual também fica limitado à janela e a alvos visíveis nela. Ambiguidade dentro do mesmo contexto continua gerando ocorrência; não escolhe arbitrariamente o primeiro alvo.
- A consulta desabilitada durante carregamento pode continuar aguardando no prazo existente. Outra janela/aplicativo em foco não recebe clique. O OCR confirma que a captura não mudou enquanto era lida; sua resposta só é reaproveitada para a mesma imagem.
- Preserva os limites, recuperação, checkpoints, emergência e continuidade da 1.3.69. A correção atende Alterar observação e também a consulta do Fluxo usada antes de abrir autos para as demais funções SAJ.

O log do usuário registra **52 linhas conferidas para: Liberar peças** e **Ações selecionadas: Liberar peças**. A verificação da interface confirmou que as caixas são independentes: clicar em Alterar observação seleciona `observacao`; Liberar peças seleciona `liberacao`; ambas marcam as duas funções. Não há troca automática entre elas. Para alterar o texto é necessário selecionar Alterar observação. Nenhuma função foi remapeada nesta revisão.

Os arquivos dos motores aprovados `robo_observacao_v12.py`, `robo_sisbajud_v9.py` e `robo_transicao_fila_v1.py` foram conservados em bytes. O complemento fica em `consulta_saj.py`, aplicado ao observador da interface integrada.

## Nome das certidões de relacionamento

O destino é calculado por uma única função: **CNJ formatado.pdf**, por exemplo `1506296-66.2022.8.26.0090.pdf`. O título interno do PDF e a sugestão de nome do navegador não determinam o nome do arquivo final. O temporário usa `CNJ.parcial.pdf`, e o histórico informa o caminho completo do PDF final na pasta da execução.

O código recente já nomeava o PDF recém-capturado pelo CNJ. Esta revisão centraliza essa regra, acrescenta o caminho explícito no log e amplia a compatibilidade de históricos com nomes prefixados. Aceita `CERTIDAO_`/`CERTIDÃO_`, com ou sem a pontuação do CNJ, validando que correspondam ao mesmo processo. Ao importar histórico, grava a nova cópia com CNJ.pdf e conserva o original. Não altera o conteúdo/título interno da certidão, a validação de CPF/CNPJ ou as regras de consulta. A alteração vale no integrado e no avulso 0.1.10.

## Testes

- 17 testes específicos da consulta: leitura nativa e alternativa por OCR simulado, contagem integral/única, rodapé fora da faixa antiga, mudança da captura, ambiguidade, foco, janela desabilitada, parada e fluxo completo consultar → selecionar → limpar → confirmar → editar → salvar → fechar → próxima pesquisa.
- 34 scripts de regressão SAJ, incluindo os testes da consulta, os 30 de continuidade e os 13 dos controles de execução, além dos controles de alvo/menu, autos, pendências, observação e planilhas.
- Windows emulado: um processo separado apresenta controles Win32, rodapé em fonte 22 acima da antiga faixa e outro Nova Pesquisa em uma segunda janela. Confirma leitura/contagem, rejeição de 1 de 10 e 0 de 0, desconsideração do campo editável, escolha e clique real no botão da janela ativa. Também foram acionadas as caixas/títulos Alterar observação e Liberar peças na interface integrada.
- Regressão do relacionamento e teste de navegador com páginas interceptadas: geração do PDF com título interno prefixado e arquivo final CNJ.pdf, validação do documento, importação de histórico prefixado e preservação do arquivo original.

As verificações usam dados fictícios e não executam atos no SAJ ou Sisbajud reais. O OCR efetivo usa o recurso local do Windows; no ambiente de testes, seu retorno é simulado. A leitura dos controles nativos e os cliques foram exercitados no Windows emulado. Mensagens/controles que o sistema não exponha podem exigir ajuste após diagnóstico.

Os históricos, a referência aprovada e as regras de desbloqueio/transferência foram preservados. O manual de teste, diagnósticos e dados de processos não acompanham a publicação.
