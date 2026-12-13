# Validação da versão 1.3.64 — aviso de situação cadastral

A mensagem “CPF/CNPJ informado não está com a situação cadastral regular/ativo na Receita Federal” é informativa e permite continuar a consulta. Não deve gerar ocorrência no resultado.

## Alteração

A classificação genérica de Receita Federal/cadastro agora distingue o aviso de situação cadastral não regular/ativa. O aviso é dispensado quando há controle de fechamento inequívoco e a mesma consulta continua aguardando a quantidade, inclusive em painel vermelho ou alerta nativo. A mensagem não é incluída nas colunas de resultado/detalhes da planilha. Uma indicação técnica breve pode aparecer no Histórico.

Mantém erros reais de cadastro, CPF/CNPJ inválido, documento truncado, limites de requisições e 3 s/100 tentativas. O aviso sem resposta numérica não vira COM ou SEM RELACIONAMENTO. Zero ainda exige certidão válida. Juntada, desdobramento, demais funções SAJ, históricos e exibição adaptável foram preservados.

## Cenários de teste

Páginas fictícias interceptadas: aviso azul/vermelho com resultado positivo, zero com certidão validada, quantidade que aparece após fechar o painel, alerta nativo positivo/zero, aviso sem quantidade, variações de caixa/acentos/CPNJ, e preservação dos erros reais. Verificação da primeira e da próxima linha, sem repetição desnecessária, com planilha conferida.

Não foram aplicadas as propostas da auditoria geral de continuidade nem implementado o encerramento de todas as pendências. Validação desta mensagem na sessão real do usuário permanece pendente.

## Resultado da verificação

Passaram 49 testes automatizados: 9 específicos do aviso e 40 de regressão de consulta, retentativas, entrada, relatórios, certidões, retomada e conexão. Os demais motores e a apresentação adaptável foram comparados byte a byte e preservados. Nenhuma operação foi enviada ao Sisbajud real.
