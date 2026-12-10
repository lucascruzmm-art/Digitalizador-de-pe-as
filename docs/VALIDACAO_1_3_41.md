# Validação local — integrado 1.3.41

Correção localizada em extrair_juiz() e juiz_cabecalho(). A função anterior podia levar à validação candidatos colaterais e não tratava corretamente algumas organizações de rótulo/valor. A versão nova prioriza o bloco de dados da ordem, ignora campos editáveis/tabelas/painéis bancários, lê texto solto/BR/spans/DIV e descarta candidatos inválidos. Somente um nome de metadados válido é aceito; divergência interrompe o fluxo antes de preparar/enviar.

## Verificação

`PYTHONPATH=tests python -m unittest test_juiz_cabecalho test_desbloqueio.Desbloqueio.test_total_cabecalho_e_todas_verdes_sem_somar_contas test_desbloqueio.Desbloqueio.test_recibo_rejeitado_retoma_sem_reenviar_ordem -v`, em desdobramento_sem_transferencia/.

- 12 casos de juiz: campo vazio e coluna da tabela antes do cabeçalho; texto após BR; rótulo/nome no mesmo DIV; nome em spans; nome com acento/apóstrofo; próximo rótulo excluído; divergência de dois nomes; repetição idêntica; somente campo/tabela não servem como cabeçalho; input readonly associado; metadado com carregamento atrasado; rejeição de números/campos misturados (alguns itens agrupados num mesmo caso).
- Dois fluxos completos de desbloqueio simulado: total do cabeçalho sem somar contas, juiz preenchido, protocolo revisado e recibo; retomada após recibo rejeitado sem repetir protocolo.
- A leitura anterior falhou numa página fictícia com rótulos concorrentes; a correção leu o nome correto no mesmo DOM. Isso verifica a fragilidade do parser, sem atribuir ao DOM real não inspecionado uma estrutura específica.
- AST e hashes confirmam que só as duas funções de extração mudaram no motor de desbloqueio. No principal mudou somente a versão. Nenhuma alteração no preenchimento das ações, revisão humana, Salvar/Protocolar, senha, diário, recibos, consultas existentes ou relacionamentos.

Dados fictícios e requisições interceptadas. Não houve desbloqueio real. A confirmação no layout real do usuário ainda é necessária; o fluxo continua parando sem enviar se não identificar um nome único e válido.
