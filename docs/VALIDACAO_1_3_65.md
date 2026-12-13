# Validação da versão 1.3.65 — documento inexistente na Receita Federal

O aviso de CPF/CNPJ inexistente na base de dados da Receita Federal passa a ter identificação específica: CPF/CNPJ INEXISTENTE. A mensagem original permanece nos detalhes; a consulta do documento não é repetida e o lote segue ao próximo processo. Não é classificado como SEM RELACIONAMENTO e não é gerada certidão para essa ocorrência.

A expressão literal com “base de dados” já podia cair no erro genérico de cadastro/RFB. O novo reconhecimento também atende formas como “CNPJ informado é inexistente na RFB”, sem depender da presença de “cadastro” ou “base de dados”, e distingue a situação nos relatórios.

## Escopo e verificação

Classificação e fluxo em painel vermelho ou alerta nativo, mensagem com/sem “base de dados”, acentos/maiúsculas/quebras de linha, preservação do aviso cadastral informativo, consulta da linha seguinte sem retentativas e exportação de Excel/CSV. Testes usam CPF/CNPJ/processos fictícios, páginas interceptadas e falhas simuladas; sem consultas reais.

A ocorrência entra no controle de erros e em Retomar erros. A rotina mantém 3 s/100 tentativas para outros erros temporários e os tratamentos de CPF/CNPJ inválido, cadastro/RFB, certidões e situação cadastral apenas informativa. Demais funções e históricos preservados. Propostas da auditoria e Todas as pendências não são implementadas nesta revisão.

Em 13/12/2026, o usuário declarou: “Aprovada a versão atual!”. A 1.3.65 passa a ser a referência aprovada no uso testado. Essa declaração não detalha quais mensagens ou combinações foram exercitadas; os testes técnicos descritos abaixo continuam sendo simulados. Veja [registro de aprovação](APROVACAO_1_3_65.md).

## Resultados

Passaram 54 testes automatizados: 5 específicos do documento inexistente e 49 de regressão do relacionamento. Na interface Windows emulada, a nova ocorrência entrou no contador e em Retomar erros; lista, barras, seleção, dados e comandos foram conferidos em quatro tamanhos de janela. Nenhum ato foi executado em sistemas reais.
