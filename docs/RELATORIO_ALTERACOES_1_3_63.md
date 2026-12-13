# Relatório de alterações — Robô Sisbajud TJSP Integrado 1.3.63

Data: 13/12/2026. Comparação: versão 1.3.61 anteriormente publicada no GitHub → versão 1.3.63. Inclui a atualização intermediária 1.3.62.

## 1. Juntada de documento no SAJ

**NEGATIVO passa a ser aceito com código padrão 938**, tanto pela coluna Status quanto pela coluna Observação quando não há Status.

| Status/classificação | Código padrão |
|---|---|
| NEGATIVO | 938 |
| IRRISÓRIO | 938 |
| SEM RELACIONAMENTO | 938 |
| PARCIAL | 939 |
| INTEGRAL | 939 |

- A associação é aplicada na leitura da planilha, na edição do status na interface e na revalidação da linha.
- Ao editar PARCIAL para NEGATIVO, o código padrão muda de 939 para 938.
- São aceitas diferenças de maiúsculas/minúsculas e espaços nas extremidades.
- Se Status e Observação existirem juntos, Status continua classificando o documento e a Observação própria mantém seu texto livre.
- A edição manual do código continua disponível. Demais validações de processo e PDF permanecem.

## 2. Relacionamento: erros que passam ao próximo processo

Antes, os avisos de cadastro/RFB eram tratados como motivo para tentar novamente o mesmo documento. Agora, o robô **registra a ocorrência e segue ao próximo processo sem repetir** quando o Sisbajud apresentar:

- Erro de cadastro na RFB/Receita Federal: resultado **ERRO_CADASTRO_RFB**.
- CPF/CNPJ inválido, incluindo a mensagem “CPF ou CNPJ inválidos.” da janela vermelha: resultado **CPF/CNPJ INVÁLIDO**. O reconhecimento também aceita variações de acento, singular/plural e a grafia CPNJ mencionada na solicitação.

A mensagem original fica no detalhe e nos relatórios. Essas ocorrências aparecem no controle de erros e em Retomar erros. Não são convertidas em SEM RELACIONAMENTO e não geram certidão negativa.

Linhas já classificadas como NÃO APTO na entrada continuam sendo puladas e disponíveis para edição, como na 1.3.61.

## 3. Relacionamento: intervalo e limite das tentativas

| Regra | Antes — 1.3.61 | Agora — 1.3.63 |
|---|---|---|
| Pausa entre tentativas por falha temporária | 5 segundos | 3 segundos |
| Limite por processo | Sem limite automático | 100 tentativas no total, incluindo a primeira |
| Centésima tentativa com resposta válida | Sem limite aplicável | Aceita normalmente a resposta |
| Centésima tentativa sem resposta confirmada | Continuava repetindo | Registra LIMITE DE TENTATIVAS e segue ao próximo processo |

- O limite abrange avisos temporários, excesso de requisições, timeouts, ausência de tabela/quantidade reconhecível e falhas temporárias ao reconstruir a pesquisa.
- Com 100 falhas, há 99 pausas; não espera novamente depois da última falha. O contador reinicia no próximo processo.
- O relatório conserva o último erro. O tempo de carregamento da página é adicional aos 3 segundos de pausa.
- Parar continua disponível, inclusive durante a espera.
- Login expirado, saída da rotina ou impossibilidade de recuperar uma pesquisa vazia ainda podem interromper o lote, por não haver como prosseguir.
- A nova regra de consulta é compartilhada pelo integrado e pelo avulso. A correção de exibição descrita a seguir pertence ao integrado.

## 4. Exibição adaptável em todos os modos do integrado

O ajuste compacto, antes concentrado no desdobramento, foi estendido ao relacionamento e às funções do SAJ:

- Encerrar pendências / Transição de fila.
- Juntar documento.
- Retirar sigilo de petições e de decisão.
- Liberar peças.
- Alterar observação.
- Desdobramento: Resultado, Desbloqueio e Transferência.
- Verificar relacionamento e aba Histórico.

Em janelas menores ou com fontes maiores, os cartões passam a resumos em linha e os controles ocupam menos espaço. No desdobramento e no relacionamento, conexão e seletor de aba ficam na mesma faixa. Os comandos inferiores podem se distribuir em duas linhas quando necessário.

A lista e as barras de rolagem continuam acessíveis; a barra das funções à esquerda é independente da rolagem das tabelas. Ao ampliar a janela, os cartões completos retornam. Seleção, dados, aba escolhida, datas e estados dos botões são preservados. O robô não altera a configuração global de escala do Windows.

## 5. Manual e modelos

Manual atualizado para a edição 1.2, referente ao aplicativo 1.3.63:

- 39 páginas, 36 capítulos e 24 capturas de demonstração.
- PDF com sumário clicável, Word editável e HTML para consulta sem internet.
- Novas capturas dos painéis compactos do SAJ e do relacionamento.
- Seis modelos de planilha vazios, com colunas de dados formatadas como Texto.
- Instruções atualizadas sobre NEGATIVO 938, erros cadastrais, 3 segundos/100 tentativas e exibição.

O manual completo e os modelos são fornecidos em pacote separado. As imagens usam dados fictícios.

## 6. O que foi preservado

- Motores e regras de desbloqueio, transferência, resultado, excesso e não-respostas do desdobramento.
- Agência de depósito 1897, segunda confirmação e etapa posterior de conferência humana.
- Motores de observação, transição de fila, sigilo e liberação do SAJ.
- Identificação dos juízes, calibrações e estrutura de entrada das planilhas.
- Edição de Processo/Documento no relacionamento e regra de múltiplos executados.
- Históricos e controles de retomada. **A atualização não zera os históricos.**

## 7. Verificações realizadas

- 40 testes automatizados de relacionamento: 15 de tentativas/avisos e 25 de regressão de entrada, consulta, relatórios, certidões, retomada e conexão.
- Verificação de exatamente 100 falhas, 99 pausas de 3 segundos, sucesso na tentativa 100 e consulta do processo seguinte após esgotar o limite.
- Verificação de RFB e documento inválido sem repetição e sem produzir falso resultado negativo.
- Interface Windows emulada em 1360×560, 1280×640, 1000×560 e 1360×850.
- SAJ e relacionamento nas escalas de fontes de 100%, 125% e 150%; desdobramento em 100% e 150%.
- Edição integrada e avulsa, F2, Esc, bloqueio de edição durante execução e conservação do Excel de entrada.
- Integridade do ZIP, hashes dos arquivos e formatos do manual conferidos.

Os testes usaram páginas e dados fictícios; não executaram atos no SAJ ou Sisbajud reais. A referência anteriormente aprovada pelo usuário permanece a 1.3.60; a 1.3.63 aguarda conferência em uso real.

## 8. Como atualizar

1. Feche o robô e preserve os históricos, calibrações, relatórios e PDFs existentes.
2. Baixe a pasta completa da versão 1.3.63 e extraia o ZIP.
3. Abra **iniciar.bat na pasta principal** e confira **Versão 1.3.63** no topo.
4. Não é necessário abrir exibicao_adaptavel.py: o integrado o carrega automaticamente.
5. O arquivo relacionamento_bancario/iniciar_relacionamento.bat abre o avulso; os ajustes de exibição deste relatório são os do integrado.
