# Versão 1.3.83

O log mostra PDF conferido seguido de spForm vazio durante a importação, interrompido pelo monitor. Depois da recuperação, os processos seguintes falham na reconferência do CNJ na Digitalização. O log não revela o conteúdo efetivamente lido nos campos; não permite afirmar que todos os casos têm a mesma causa de leitura.

O monitor aguarda até três segundos por spForm vazio e sem botões somente na fase importar o PDF correspondente. Não envia teclas nem confirma algo nesse formulário. Se persistir, gera ocorrência; Aviso genérico não é ignorado. O restante da importação mantém seus limites e verificações existentes.

A reconferência anterior aceitava apenas o CNJ inteiro ou a divisão 13+7. Agora aceita até quatro segmentos contíguos na mesma linha, com pequenas variações de altura, exigindo concatenação exata dos 20 dígitos. Se a leitura nativa não confirmar, tenta OCR local em uma faixa restrita do cabeçalho e confere o mesmo número completo. A janela deve continuar sendo a mesma. Divergência mantém bloqueio da juntada. O sinal de reconferência só é removido após sucesso.

Testes simulados: CNJ inteiro e em dois/três/quatro segmentos, baseline, linhas diferentes, prefixo e número divergente; spForm breve e persistente, Aviso; método integrado de reconferência por controles e OCR; método real juntar_pdf com monitor ativo e spForm breve entre importação e Salvar, com interações externas simuladas. Passaram também 30 testes de continuidade, pendências tardias e novas tentativas da liberação. Sem operação no SAJ real; validação do usuário pendente.

Juntada com salvamento incerto continua pendente e não é repetida automaticamente. Históricos, interface, códigos de documento (incluindo NEGATIVO 938), demais funções e referência aprovada 1.3.79 preservados.
