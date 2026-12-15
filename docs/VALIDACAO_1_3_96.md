# Versão 1.3.96

## Diagnóstico

A janela Assinar e Liberar foi validada pelo usuário na 1.3.95. O log mostra que, após Alt+A e a espera de gravação, a janela ativa era spForm, com identificador diferente da moldura dos autos conhecidos e habilitados. Por isso o atalho de limpeza foi bloqueado. As tentativas seguintes, limitadas a três segundos, também não concluíram o retorno.

Entre a ausência confirmada de sigilo e o início da liberação, o log mostra aproximadamente um segundo. A seleção das peças consumiu aproximadamente três segundos; havia busca sequencial de até um segundo por cada estado e pausa fixa de um segundo após o clique.

## Alterações

- Após a liberação confirmada, restaura o foco somente na moldura conhecida do mesmo SAJ, com página disponível e habilitada. Confere foco e ausência de diálogo antes do atalho.
- Usa Alt+L diretamente nesse retorno, sem pesquisar o botão Limpar por imagem/OCR; continua exigindo o campo Processo vazio antes da próxima consulta.
- Preserva a liberação concluída se a limpeza falhar. Não repete assinatura por falha de navegação.
- Recuperação após liberação pode usar até dez segundos por tentativa e trinta no total. Não adiciona espera fixa: termina assim que a tela fica pronta. Demais contextos mantêm seus limites.
- Quando a ausência de sigilo já foi verificada, evita preparar novamente o foco da árvore superior antes da liberação.
- Selecionar todas consulta imediatamente os dois estados da caixa. Aguarda somente se nenhum aparecer e confirma a marcação depois de clicar, sem a pausa fixa anterior.
- Preserva os oito segundos de espera para gravação pelo SAJ e as proteções contra repetição de gravação incerta.

## Verificação

57 scripts passaram. O teste novo simula dois processos consecutivos: assinatura por Alt+A, foco em spForm após a assinatura, retorno aos autos, Alt+L e próxima consulta. Verifica uma assinatura por processo, sem recuperação desnecessária. Um modal que mantém a moldura desabilitada é rejeitado e não recebe o atalho. A seleção inferior usa leitura imediata dos dois estados e mantém a confirmação de caixa marcada. Testes de assinatura direta/encadeada, erros, ausência de peças, F12, recuperação, relatórios XLSX e demais funções também passaram.

São testes automatizados e simulações locais; a nova continuidade requer validação no SAJ real. Não há estimativa garantida de ganho de tempo no computador do cartório. Históricos e bases aprovadas preservados. Referência 1.3.94 mantida; a aprovação parcial da assinatura na 1.3.95 está registrada em VERSAO.json. Minutar avulso permanece separado.
