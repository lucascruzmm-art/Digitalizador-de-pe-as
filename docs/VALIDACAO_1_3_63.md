# Validação 1.3.63

## Alterações

- RFB/Receita Federal e CPF/CNPJ inválidos do Sisbajud: registrar e seguir sem repetir. Conserva o texto original do aviso, inclusive o modal vermelho e alerta nativo.
- Outros avisos e timeouts: 3 s, máximo de 100 tentativas por processo incluindo a primeira, 99 pausas se todas falharem. Sucesso na centésima aceito. Falhas de reconstrução também entram na contagem. Ao esgotar, registra e segue com nova pesquisa vazia.
- Novos estados CPF/CNPJ INVÁLIDO e LIMITE DE TENTATIVAS entram no relatório, no contador de erros e em Retomar erros.
- Todas as funções SAJ, o desdobramento, o relacionamento e o Histórico foram incluídos na revisão da apresentação. O modo compacto reduz cartões e mantém lista, comandos e rolagem acessíveis em janelas menores. Não altera o tamanho global dos elementos do Windows.
- Juntada NEGATIVO 938 da 1.3.62 e demais motores preservados. Sem apagar históricos.

## Verificações

Testes com Playwright e páginas interceptadas, sem consultar dados reais: erros permanentes sem repetição e continuação da próxima linha, 100 falhas/99 pausas, sucesso na tentativa 100, novo contador por processo, limite de reconstrução, avisos temporários, cancelamento e relatórios. Verificação da interface Windows emulada em múltiplos tamanhos e escalas, com rolagem, seleção, dados e botões. Validação na sessão real do usuário permanece pendente.


## Resultados

- 40 testes automatizados de consulta, retentativas, entrada, relatórios, retomada e conexão passaram (15 de tentativas e 25 de regressão).
- Interface Windows emulada: SAJ nas seis funções individuais e em conjunto, quatro tamanhos, Histórico e barras, a 96/120/144 dpi (100%/125%/150%).
- Relacionamento: quatro tamanhos nas três escalas, barras vertical e horizontal, seleção/aba/dados preservados, comandos e novas ocorrências em Retomar erros.
- Desdobramento: quatro tamanhos a 96/144 dpi, modo compacto, datas/seleção e comandos preservados.
- Edição integrada/avulsa do relacionamento: Processo/Documento, F2, Esc, validação e bloqueio durante operação passaram.
- Manual: 39 páginas, 36 capítulos, 24 capturas e seis modelos vazios; PDF/Word/HTML e pacote conferidos.

Os testes de 100 falhas usaram página fictícia e encurtaram apenas digitação e esperas para execução: verificaram os parâmetros de produção de 3 segundos e 100 tentativas, 99 pausas, registro da falha e consulta do processo seguinte. Nenhum acesso ao Sisbajud real foi realizado.
