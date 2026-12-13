# Validação da versão 1.3.69

Revisão autorizada para tratar janelas inesperadas e falhas contornáveis das rotinas SAJ do integrado. A versão 1.3.65 permanece como referência aprovada. Esta revisão aguarda teste do usuário no SAJ real.

## Comportamento

A continuidade deixa de depender da antiga caixa Ignorar erros. A interface informa **Ocorrências: anotar e continuar**. O motor mantém o processo com erro pendente, preserva os checkpoints confirmados, tenta recuperar a tela e segue o lote. Se houver outras ações independentes no mesmo processo, tenta executá-las após recuperar e reconfirmar seu número. A função que falhou não é repetida automaticamente. Uma falha de contexto pode impedir as ações que dependem dele, sem declarar sucesso.

| Situação | Tratamento |
| --- | --- |
| Mensagem técnica nativa do SAJ | Registra os detalhes e tenta dispensar por Cancelar, Fechar ou OK identificado. A ação afetada fica pendente. |
| Janela nova | Registra título, texto acessível, botões, processo, etapa e captura. Prefere Cancelar/Fechar; um único OK de reconhecimento também pode ser usado. |
| Pergunta de confirmação inesperada | Não escolhe Sim, Salvar, Excluir ou Confirmar. Tenta Cancelar/Fechar. Recupera o contexto antes de prosseguir. |
| Importar arquivo | É esperado na etapa de importação. Na recuperação pode ser cancelado por botão identificado. Abrir em outro contexto gera ocorrência. |
| Pendências e Prazos / confirmação de limpar observação | Conserva o tratamento específico já existente. |
| Autos fechados | Descarta a referência antiga; a consulta volta pelo Fluxo, com nova abertura dos autos. |
| Juntada com salvamento sem confirmação | Mantém pendente e não repete automaticamente. Ações e retiradas confirmadas conservam seus checkpoints e resumos. |
| Linha inválida ao continuar/repetir erros | Anota a ocorrência de entrada e prepara as demais linhas válidas. |
| Sessão encerrada ou histórico essencial indisponível | Avisa e interrompe; mantém os processos restantes para continuação. |

A janela precisa pertencer ao processo SAJ identificado. A dispensa usa mensagem dirigida ao botão nativo conferido, sem Enter/Esc global. Outro aplicativo em primeiro plano não recebe esse clique. Se não houver botão identificável ou se a tela não puder ser reconfirmada, o robô pode precisar interromper por impossibilidade de continuar.

## Prazos

- Limpar e conferir o campo Processo, inclusive nas esperas que antes repetiam a cada seis segundos: até 30 segundos.
- Recuperação local: três tentativas, cada uma com até 10 segundos. Só avança após confirmar a preparação da tela.
- Etapa sem avanço: até 90 segundos; uma mudança real de etapa renova este prazo. Cada petição sinaliza seu avanço individualmente. O prazo de limpeza não se renova por alternância de mensagens internas.
- Perda de conexão identificada: exibe Aguardando SAJ e tenta recuperar por até 180 segundos. Só libera a próxima ação/linha após a recuperação conferida.

Os limites são conferidos nos pontos de verificação do motor. Chamadas externas/nativas que não devolvam o controle precisam retornar para que a interrupção seja processada. Parar e emergência pelo mouse continuam tendo prioridade.

## Registro e continuação

O Resultado usa **Erro SAJ | Processo pendente**. O histórico mantém a causa técnica, as ações concluídas e pendentes. Em `ocorrencias_saj`, o diagnóstico auxiliar guarda JSON e captura da janela quando disponível. Não grava campos editáveis/senhas no texto do diagnóstico. A captura pode conter dados do processo exibido; permanece na máquina, sem envio automático. O catálogo deduplica ocorrências iguais durante a execução, mas não inventa automaticamente novas regras de confirmação.

Após impossibilidade de continuar, o aviso **SAJ indisponível** aparece sobreposto. O operador pode restabelecer o SAJ e escolher Continuar, repetindo o último processo ou seguindo ao próximo. O último não é marcado como concluído por ter sido interrompido. Valem as regras existentes de retomada/checkpoints e de repetição explícita da linha escolhida. Não há aviso falso de Lote concluído.

## Verificações

Foram exercitados 30 testes específicos simulados, cobrindo mensagens técnicas e novas, botões ambíguos/desabilitados, janelas de outro programa, confirmações inesperadas, diagnóstico local, prazos, desconexão de 180 segundos, recuperação local, parada manual/mouse, reconstrução dos autos, reconferência de processo, falha entre funções, juntada incerta, checkpoints, entrada inválida na retomada e falha no histórico essencial.

A regressão SAJ verifica as rotas do Fluxo/autos, reconhecimento de títulos, menus/cadeados, presença do grupo sigiloso, Cadastro/F5, pendências, observações e resumos. As expectativas antigas de interrupção incondicional depois de qualquer falha foram atualizadas para a continuidade limitada; as verificações de alvo, foco e contexto foram conservadas.

No Windows emulado, um segundo processo apresentou um diálogo Win32 com mensagem e OK. Foram conferidos a leitura, a captura, o clique dirigido e o fechamento real do diálogo; uma janela de outro aplicativo foi ignorada. A interface integrada foi exercitada nos três modos com motores substituídos, incluindo pausa, emergência, continuação e conclusão sobreposta. O aviso de indisponibilidade, as seis funções SAJ individuais/combinadas, o Histórico e quatro tamanhos de janela também foram verificados.

Também passaram os 89 testes de relacionamento e os quatro testes de pausa do desdobramento. Os arquivos de ambos os motores e do principal aprovado foram comparados à 1.3.68 e permanecem idênticos em bytes.

Não houve operação em SAJ/Sisbajud real. A identificação automática cobre os controles e textos que o Windows expõe; diálogos desenhados sem esses controles podem exigir adaptação a partir do diagnóstico. Nenhum conjunto de testes antecipa todas as mensagens possíveis do SAJ.

## Preservação

Os motores de relacionamento e desdobramento, as regras financeiras, os juízes, os códigos de juntada, as planilhas de origem e os históricos existentes não foram alterados/apagados. Mantém os controles globais da 1.3.68. Esta revisão não implementa Todas as pendências. Manual de teste e diagnósticos de processos não acompanham a publicação.
