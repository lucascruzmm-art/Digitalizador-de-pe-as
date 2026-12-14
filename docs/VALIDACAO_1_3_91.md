# Versão 1.3.91

## Problema e comportamento

Uma falha na localização do Limpar, depois das ações documentais, encerrava a linha como erro. A recuperação repetia verificações semelhantes e podia esgotar três tentativas quase imediatamente, sem conseguir restabelecer a consulta.

Agora a falha de limpeza é separada da conclusão das ações. Se a navegação for recuperada, o resultado mantém os resumos concluídos e informa a recuperação. Alt+L é alternativa ao Limpar não localizado, somente na página de autos confirmada, ativa, disponível e sem modal. Exige campo Processo vazio antes da próxima consulta; no formulário Liberar o mesmo atalho não é usado para limpeza.

Na recuperação, o modal ativo do próprio SAJ pode ser dispensado por Cancelar/Fechar/OK técnico, ou Alt+F e X quando não houver botão reconhecido. Não confirma Sim/Salvar/Excluir/Protocolar. Confere que o alvo desapareceu. Sessão e conexão continuam seguindo tratamento específico. Pode devolver foco ao SAJ conhecido sem fechar outro programa.

O Cadastro de Petições e a Digitalização admitem Alt+F como alternativa a Fechar/X não localizado, usando a página auxiliar identificada. Não fecha a moldura principal. A última estratégia de recuperação pode fechar os autos e o Fluxo identificado e reabrir a pesquisa pelo Fluxo de Trabalho; a próxima consulta volta a confirmar o CNJ completo.

As retentativas abrangem erros de entrada e execução de Petições, Decisão, Liberação e Observação. Há no máximo duas reconsultas de recuperação compartilhadas entre essas funções no mesmo processo, além da tentativa inicial. Ações já concluídas não são repetidas. Ao esgotar o limite, as restantes ficam pendentes e a recuperação prepara a próxima linha. Juntada não recebe repetição automática, para evitar duplicar documento.

Os envios reais de Salvar da petição, Remover sigilo e Alt+L da liberação ficam marcados até a confirmação. Se falharem depois do envio, a ação fica pendente de conferência; não é repetida automaticamente. Retiradas de petições já salvas antes de uma falha posterior permanecem no resumo.

## Prazos e registros

A recuperação local distribui orçamento de dez segundos entre três estratégias, com pequenas esperas quando a falha for imediata. A conexão identificada conserva o limite de três minutos; sessão encerrada, tela ainda não recuperável e parada solicitada continuam podendo pausar. A etapa informa que a recuperação local esgotou estratégias, sem afirmar que a ação documental necessariamente falhou.

Registra retentativas, janelas dispensadas e diagnóstico da navegação, incluindo janela ativa, classe, retângulo e disponibilidade da página. Histórico essencial e checkpoints preservados. Nenhum histórico foi zerado.

## Verificação

- 52 scripts de regressão passaram.
- Atalhos em controles reais do Windows, em ambiente emulado: Alt+L esvazia o campo; Alt+F fecha a página auxiliar e mantém a moldura aberta; cliques nativos Limpar/Salvar continuam funcionando.
- Alt+L recusado na Digitalização, com autos não confirmados, outro programa ativo ou formulário Liberar sobreposto.
- Fechamento de modal sem botão reconhecido; confirmação do alvo fechado; moldura principal recusada.
- Uma ou duas falhas antes de gravar recuperam a mesma linha; três falhas ficam pendentes. O limite é compartilhado entre ações.
- Erro apenas na limpeza preserva conclusão e não repete ações documentais.
- Gravação incerta não repetida; quantidades anteriores preservadas.
- Testes de sessão/conexão, parada de emergência, retomada, juntada, seleção e ausência de peças mantidos.

Referência aprovada 1.3.83. Revisão pendente de validação no SAJ real.
