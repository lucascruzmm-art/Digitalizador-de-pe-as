# Desdobramento sem transferência — avulso 0.1.3

## Correção 0.1.3 — retorno à lista e PDF final antes de voltar

Corrige a falha “Voltar à lista de Ordens Judiciais: esperava um alvo visível, encontrei 0”. Reconhece ícones de retorno fora de botões, ícones de fonte, links e o texto clicável do breadcrumb, inclusive quando não há `role` de botão/link.

Após retornar, só reutiliza a lista se o processo, as duas datas e as linhas da consulta estiverem confirmados. Se o controle não for identificado, não produzir navegação ou a tela tiver perdido os filtros, reabre a consulta conhecida de Ordens Judiciais e refaz a busca do mesmo processo e período. Isso permite continuar outras ordens do processo e, depois, Limpar e seguir ao próximo. A navegação é restrita ao Sisbajud; sessão fora dele ou reconstrução impossível interrompem o lote.

O PDF individual é registrado após validação. Quando todos os documentos respondidos estão prontos, o PDF final com o número do processo é gravado antes do retorno. Uma falha de navegação deixa assim o documento já gravado disponível. O Histórico mostra gravação do PDF, tentativa de retorno e eventual reconstrução.

**Atualizar:** com o avulso fechado, substitua `motor.py` e `robo_desdobramento.py`. Não é necessário reinstalar bibliotecas ou modificar preferências. O iniciador continua `iniciar_desdobramento.bat`. O principal permanece intacto.

Verificação: 36 casos locais de regras, calendário, consultas, conexão, identidade, PDFs e retorno, mais o teste gráfico no Windows emulado. Os oito casos de retorno cobrem ícone sem botão, ícone de fonte, span sem href, ausência de controle, texto sem ação, filtros perdidos, domínio externo e ciclo completo com múltiplas ordens/PDF/avanço ao próximo processo. No primeiro conjunto, as asserções da conexão passaram, mas a limpeza do perfil temporário do Chromium falhou; o teste passou isoladamente após corrigir o encerramento dos processos privados do próprio teste. Nenhum navegador do usuário é encerrado por essa alteração de teste. A revisão aguarda validação no Sisbajud real.

## Histórico — correção 0.1.2 — identificação do detalhamento e progresso

A conferência de identidade passa a aguardar até 30 segundos pelos valores completos do processo e protocolo, em vez de conferir imediatamente após aparecer o rótulo do protocolo. Reconhece dados associados aos rótulos no texto e em campos de formulário visíveis (valores de inputs não aparecem em `inner_text`). Aceita o CNJ completo com ou sem máscara. Exige confirmação exata e estável dos dois identificadores antes de ler valores ou exportar PDF; dados ausentes, ambíguos ou diferentes continuam bloqueando a ordem. Se não confirmar, o erro informa esperado e lido.

A tela e o Histórico agora mostram a etapa do calendário (data, ano, mês, dia), a confirmação de cada data, a consulta e a espera pelos identificadores. Uma parada manual durante essas etapas continua registrada como interrupção pelo operador.

O fim do lote informa **FINALIZADO COM ERROS** ou **FINALIZADO COM PENDENCIAS**, quando aplicável, e exibe as contagens. O término do percurso não é apresentado como sucesso das ordens que falharam. A linha de cada processo mantém seu resultado real e os detalhes.

**Atualização:** feche o avulso e substitua `motor.py` e `robo_desdobramento.py`. Não é necessário reinstalar bibliotecas, refazer a planilha ou mudar preferências. Abra pelo mesmo `iniciar_desdobramento.bat`. O programa principal não foi alterado.

Verificação local: 28 testes de regras, calendários, conexão, consulta, PDFs e identidade, mais um teste gráfico no Windows emulado. Casos novos: valor chegando depois do rótulo, número em input somente leitura, CNJ sem máscara, número fora do campo de identidade, processo/protocolo errado, parada durante a confirmação e falha de identidade sem PDF ou mensagem de sucesso. A revisão aguarda validação no Sisbajud real.

## Histórico — correção 0.1.1 — calendário e recuperação

Corrige as falhas “Seletor de ano do calendário: ... encontrei 0”, “element is not stable / detached from the DOM” e a recuperação que procurava a aba de filtros antes de o aplicativo do Sisbajud terminar de carregar.

O robô agora aguarda o cabeçalho, a estabilidade dos controles e cada mudança de etapa (anos, meses, dias). Reconsulta os controles no DOM quando o calendário é recriado. Usa o calendário visível associado ao campo, quando o site informa esse vínculo, e confirma o fechamento antes de abrir o outro calendário. Na recuperação, aguarda o campo ou a aba de filtros aparecerem.

**Atualizar a 0.1.0:** feche o avulso e substitua `motor.py` e `robo_desdobramento.py` pelos arquivos desta versão. Não é preciso reinstalar bibliotecas nem alterar o robô principal, a planilha ou as preferências. Pode também baixar a pasta completa e manter sua `.venv` local. Abra pelo mesmo `iniciar_desdobramento.bat`. Antes de retomar os testes, deixe o Sisbajud na consulta Ordens Judiciais.

Verificação: 18 testes de regressão, 3 testes específicos de calendário atrasado/animado/recriado e recuperação com aplicativo carregando, mais um teste gráfico no Windows emulado passaram. Os testes usam páginas simuladas e não confirmam automaticamente o resultado no Sisbajud real; esta revisão aguarda novo teste do usuário.

Versão avulsa para testes, baseada no fluxo informado pelo usuário. Executa consultas e exporta os PDFs no Sisbajud com Playwright. Não integra nem modifica o robô principal. Não usa o protótipo antigo de reconhecimento de imagens da pasta `desdobrar_ordens/`.

## Instalação e uso

1. Mantenha todos os arquivos desta pasta juntos e execute `instalar_bibliotecas.bat` uma vez. Requer Python 3 e Edge ou Chrome instalados. O instalador cria um ambiente `.venv` próprio; não é necessário instalar um navegador adicional do Playwright.
2. Abra `iniciar_desdobramento.bat`.
3. Carregue Excel `.xlsx` com **uma coluna** intitulada **Processo** ou **Número do Processo**, em formato Texto. O botão **Modelo Excel** gera um exemplo em branco. Aceita CNJ com pontuação ou os 20 dígitos; CSV também é aceito. Não aceita números armazenados como valores numéricos do Excel, pois podem perder dígitos.
4. Escolha a pasta dos resultados e preencha **Data inicial** e **Data final**, em `DD/MM/AAAA`. As duas datas são obrigatórias e a inicial não pode ser posterior à final.
5. Clique em **Abrir navegador**, faça o login e abra **Ordens Judiciais**: `https://sisbajud.cnj.jus.br/ordem-judicial`.
6. Clique em **Verificar navegador**, selecione a aba e use **Iniciar lote** ou **Executar selecionados**.

A conexão local usa por padrão a porta 9223 e o mesmo perfil do robô de relacionamento. Assim, a sessão autenticada existente pode ser reaproveitada. O campo **Conexão** permite mudar a porta. Não há leitura de senhas nem cópia de cookies. O navegador permanece aberto ao terminar.

## Fluxo

- Seleciona **Busca por filtros de pesquisa**, limpa a consulta e confere que o campo do processo está vazio.
- Abre cada calendário do site pelo respectivo ícone e seleciona ano, mês e dia. Confirma as duas datas preenchidas, insere o processo, confere seus dígitos e clica em **Consultar**.
- Percorre todas as páginas de resultados e reúne todas as ordens do processo. Confere as datas de protocolamento das ordens retornadas contra o período escolhido.
- Para situações diferentes de **Respondida**, registra literalmente a situação em Resultado, como “Consolidando respostas”, e continua nas demais ordens.
- Para cada ordem Respondida, abre **Ações → Detalhar** na própria linha e confirma processo/protocolo no detalhamento.
- Lê o(s) total(is) de **Valor bloqueado (bloqueio original e reiterações)**. Se houver vários executados, soma esses totais. A dívida repetida na coluna **Valor** das linhas de **Bloqueio de valores** é considerada uma única vez, sem somar valores repetidos dos bancos. Valores de dívida divergentes ou dados não identificados exigem conferência e geram erro; valores ausentes nunca são presumidos como zero.
- Aguarda valores estáveis antes de classificar. Clica em **Exportar PDF**, captura o PDF original na aba `blob:`, valida título/processo/protocolo e salva os bytes. Fecha somente essa aba e volta à aba da ordem.
- Usa a seta de retorno interna do Sisbajud. O link interno **Ordens Judiciais** é alternativa quando a seta não tem identificação acessível. Continua nas demais ordens; ao terminar o processo, clica em **Limpar** e repete o ciclo, reaplicando o período.

Nenhuma ação de transferência, desbloqueio, depósito judicial, protocolo ou botão Salvar da ordem é acionada.

## Classificação

| Valor bloqueado | Observação |
|---|---|
| R$ 0,00 | NEGATIVO |
| R$ 0,01 a R$ 149,99 | IRRISÓRIO |
| A partir de R$ 150,00 e menor que a dívida | PARCIAL |
| Igual ou maior que a dívida | INTEGRAL |

Bloqueio superior à dívida recebe INTEGRAL e a indicação de excesso nos detalhes. Os cálculos usam centavos exatos, sem arredondamento de ponto flutuante. Segue a informação do usuário de que não há dívidas menores que R$ 150.

Para várias ordens, a coluna **Observação** reúne as classificações na sequência da lista: `NEGATIVO/PARCIAL`, por exemplo. Ordens ainda não respondidas ficam detalhadas em **Resultado** e na aba **Ordens**, sem receber classificação artificial. O Resultado mostra quantas ordens foram concluídas. Uma consulta sem ordens é registrada como “Nenhuma ordem encontrada”. Processos repetidos na entrada são consultados uma vez e recebem o mesmo resultado nas respectivas linhas.

## Arquivos

A pasta escolhida recebe uma subpasta nova por execução: `Execucao_001`, `Execucao_002` etc.

- **`número-do-processo.pdf`**: PDF final do processo. Quando há várias ordens, reúne os PDFs das ordens Respondidas na mesma sequência das classificações. Havendo erro na captura de alguma ordem, não é gerado um PDF final que pareça completo; os documentos individuais já validados são mantidos.
- **`ordens/número-do-processo/protocolo.pdf`**: documento original de cada ordem, preservado separadamente.
- **`RESULTADO.xlsx`**: planilha com **Número do Processo**, **Observação** e **Resultado**. A aba **Ordens** contém protocolos, situações, datas, valores, classificações e caminhos dos PDFs individuais.
- **`ENTRADA_CONSULTADA.xlsx`**: cópia dos processos selecionados para a execução.
- **`estado_execucao.json`**: registro atualizado do andamento para conferência; não é importado automaticamente nesta versão.
- **`PARAMETROS.json`**: período e regra de irrisório usados na execução.

A planilha original é preservada. O botão **Exportar Excel** permite salvar outra cópia do resultado; bloqueia a sobrescrita da entrada. PDFs e planilhas usam gravação por arquivo temporário e substituição após conclusão.

## Retomada e interrupções

**Retomar pendentes** reconsulta processos que não foram concluídos, incluindo respostas ainda em consolidação. **Retomar erros** considera apenas processos com erro real. Cada retomada cria outra pasta de execução; os PDFs de processos concluídos anteriormente permanecem nos caminhos originais. A planilha consolidada inclui todas as linhas carregadas. O tempo continua sem contar a pausa.

A retomada funciona na sessão atual do aplicativo; não há retomada automática do JSON após fechar o programa. Para consultar novamente ordens/processos já concluídos, use Iniciar lote. Se mudar o período depois de executar, use Iniciar lote para reconsultar todos com as novas datas; não permite misturar uma retomada com período diferente.

Erros de uma ordem são anotados e o programa tenta recuperar a consulta para continuar. Parada manual, limite de requisições, sessão fora do Sisbajud ou recuperação impossível interrompem o lote. Nenhuma espera automática de horas nem repetição de protocolos é realizada. A aba Histórico registra o motivo e os erros de identificação dos controles.

## Validação desta entrega

Testes locais com páginas simuladas e requisições interceptadas: regras de classificação, datas, calendários com campos somente leitura, várias ordens e paginação, situações pendentes, validação e união de PDFs, limites, entrada/saída e preservação dos arquivos. Teste gráfico separado com serviço simulado verifica a interface no Windows emulado.

Esta é a primeira versão avulsa e ainda precisa ser validada pelo usuário no Sisbajud real. Os seletores foram construídos a partir do fluxo e das imagens fornecidos; se o site apresentar uma estrutura diferente, a rotina registra a falha de identificação para ajuste. Não exige calibração de imagens.
