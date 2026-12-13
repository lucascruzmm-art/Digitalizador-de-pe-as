# Validação da versão 1.3.66 — zero à esquerda no relacionamento

A importação restaura um zero em CPF com 10 dígitos ou CNPJ com 13 dígitos quando os dígitos verificadores do documento resultante conferem. A validação matemática se aplica somente à restauração; documentos completos mantêm a regra anterior. Não completa outros tamanhos nem valores com sinais, letras ou expoentes textuais.

A interface integrada e a avulsa mostram o documento corrigido. A consulta recebe o CPF completo ou a raiz do CNPJ, conforme a regra já existente. Resultado e Entrada Consultada exportam o número como texto, preservando o zero. Detalhes mantêm o valor recebido e a restauração aplicada, inclusive após resultado ou edição do processo. O Excel/CSV de origem permanece intacto.

Uma linha antiga NÃO APTO pode voltar a PENDENTE após essa restauração, mas falhas no número do processo continuam impedindo a consulta. A normalização antecede o agrupamento de executados; o mesmo documento com e sem o zero restaurado não é tratado como dois executados. Documentos distintos continuam sujeitos à regra anterior de múltiplos executados.

## Verificação

Os testes usam documentos/processos fictícios, Excel/CSV temporários, interface Windows emulada e páginas locais com requisições interceptadas. Não executam atos em sistemas reais.

Passaram **66 testes automatizados**: 12 específicos da restauração e 54 de regressão do relacionamento, após repetição isolada do teste de conexão CDP. Na execução inicial, esse teste concluiu suas verificações e falhou na limpeza do perfil temporário do Chromium (diretório ainda ocupado); a repetição passou sem alteração no motor. A interface Windows emulada confirmou a importação, exibição do número corrigido, reavaliação após edição e preservação do arquivo original no integrado e no avulso. A consulta local confirmou o CPF corrigido, a raiz do CNPJ corrigido, a deduplicação e a continuação após uma linha inapta.

A referência aprovada continua sendo a [1.3.65](APROVACAO_1_3_65.md). A 1.3.66 aguarda conferência do usuário. Históricos, motores de desdobramento/SAJ e regras dos avisos cadastrais foram preservados. Não inclui propostas da auditoria de continuidade nem Todas as pendências.
