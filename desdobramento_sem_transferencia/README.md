# Desdobramento sem transferência — avulso 0.1.7

## Integração 1.3.59 — regras vigentes

A versão integrada mantém Resultado, Desbloqueio e Transferência. Negativos só têm ações/PDF com Resultado marcado; irrisórios só cancelam não-respostas junto com Desbloqueio; parcial/integral só cancelam junto com Transferência. Resultado permite o PDF das categorias sem operação financeira. Excesso nunca tem ação/PDF e fica como `Valor excedente | Pendente de desbloqueio`. Nova caixa Sem restrição de período na interface integrada. Histórico preservado. As seções abaixo são registros históricos; consulte a tabela vigente no README principal.

Motor 0.1.7 aprovado pelo usuário em 10/12/2026: “Versão aprovada!”. Integrado ao principal 1.3.36 pela função Rotina Sisbajud → Desdobrar ordem, mantendo o iniciador avulso disponível nesta pasta. A integração aguarda validação própria. Usa Playwright na página Ordens Judiciais do Sisbajud e preserva a planilha de entrada. Apenas os imports foram adaptados para uso como pacote; as funções de consulta, classificação e PDF foram preservadas.

## Desbloqueio no integrado 1.3.41

A revisão 1.3.41 corrige a leitura do juiz nos metadados da ordem, sem confundir campos editáveis e tabelas. O módulo `desbloqueio.py` acrescenta o fluxo de desbloqueio de irrisórios na interface integrada, com revisão humana individual e diário para impedir reenvios. O critério usa somente o total do cabeçalho (positivo e menor que R$ 150), sem somar ou classificar as contas. Seleciona Desbloquear valor nas instituições verdes e conserva os valores automáticos do site. Resultado sem Desbloqueio continua usando o motor 0.1.7 aprovado e o iniciador avulso de sempre. Detalhes de uso e atualização no README da pasta principal.

## Atualização 0.1.7 — aceitar os dois títulos de detalhamento do Sisbajud

O PDF rejeitado preservado pela 0.1.6 confirmou a causa: o Sisbajud também exporta documentos com o título **DETALHAMENTO DA ORDEM JUDICIAL DE DESDOBRAMENTO DE BLOQUEIO DE VALORES**. A validação anterior aceitava apenas **DETALHAMENTO DA ORDEM JUDICIAL DE BLOQUEIO DE VALORES**. Assim, um documento da ordem correta era recusado antes de receber seu nome final.

Esta revisão aceita expressamente esses dois títulos. Processo e protocolo continuam obrigatórios e devem corresponder à ordem consultada. Documentos com outros títulos, processo errado ou protocolo errado continuam rejeitados e preservados em `_diagnostico_pdf/`.

O ciclo é o mesmo: consultar o processo, abrir Ações > Detalhar da primeira ordem e salvar `processo.pdf`; consultar novamente o mesmo processo/período, abrir Ações > Detalhar da segunda ordem pelo seu protocolo e salvar `processo (1).pdf`. A terceira recebe `processo (2).pdf`. Cada arquivo original é preservado individualmente, e as classificações confirmadas entram em Observação separadas por `/`. Não há mudança de calendário, cálculos ou operações bancárias.

**Atualizar a 0.1.6:** feche o avulso e substitua `motor.py` e `robo_desdobramento.py`. Não precisa reinstalar bibliotecas. Reexecute apenas os processos que falharam; a nova execução criará sua própria pasta de resultados.

Verificação: dez testes de títulos, identidade e preservação de arquivos, mais dois testes de Chromium com duas/três ordens e títulos mistos, consulta independente, lista reordenada, nomes individuais, bytes originais e classificações separadas. Os dois PDFs reais fornecidos foram conferidos localmente: a rejeição do segundo foi reproduzida na 0.1.6 e ambos foram aceitos na 0.1.7 com suas respectivas identidades. O PDF da segunda ordem segue rejeitado quando se espera o protocolo da primeira. Os anexos reais não estão incluídos no repositório ou pacote. Esta revisão aguarda execução no Sisbajud pelo usuário.

## Histórico 0.1.6 — preservar o PDF recusado para diagnóstico

O fluxo permanece: abrir os três pontinhos da primeira ordem, Detalhar, Exportar PDF e salvar `processo.pdf`; fazer nova consulta do mesmo processo/período, localizar o protocolo da segunda ordem, abrir seus três pontinhos, Detalhar, Exportar PDF e salvar `processo (1).pdf`. Cada ordem gera seu próprio arquivo. A seleção usa o protocolo para não confundir ordens quando a lista muda de posição.

O teste real da 0.1.5 ainda apresentou rejeição do título do segundo PDF. Esta revisão **não declara resolvida a causa dessa rejeição**. Ela preserva os bytes do PDF recusado na subpasta `_diagnostico_pdf/` da execução, com o nome previsto para a ordem, e registra o caminho no erro. Um JSON auxiliar informa o protocolo esperado, motivo da rejeição e início do texto extraído. Candidatos repetidos são deduplicados; candidatos diferentes ganham sufixo `.tentativa2`, sem substituir arquivos anteriores.

O documento rejeitado não entra na lista de PDFs concluídos nem gera classificação de sucesso. Os PDFs válidos anteriores permanecem salvos. Nenhuma validação de título, processo ou protocolo foi removida.

**Atualizar a 0.1.5:** feche o avulso e substitua `motor.py` e `robo_desdobramento.py`. Não é preciso reinstalar bibliotecas. Execute somente um processo que falhou com duas ordens; se houver nova rejeição, envie o arquivo da segunda ordem que o log indicar em `_diagnostico_pdf/`. Assim será possível examinar o documento efetivamente rejeitado, em vez de inferir seu conteúdo pelo primeiro PDF.

Verificação local: cinco testes de preservação/validação e cinco testes de Chromium, incluindo consultas independentes para duas/três ordens, lista reordenada e falha na segunda preservando o primeiro PDF e a evidência. Não houve teste nesta revisão no Sisbajud real.

## Consulta independente por ordem (desde 0.1.5) — consultar novamente antes de cada ordem seguinte

Aplica o ciclo solicitado pelo usuário: consulta o processo, detalha e salva a primeira ordem; volta, recarrega a página de Ordens Judiciais, faz uma nova consulta do mesmo processo com o mesmo período e seleciona o protocolo da segunda ordem. Repete a consulta independente para a terceira ordem e as seguintes.

A nova consulta não reaproveita a lista anterior: reconstrói o aplicativo da página e reaplica processo/data inicial/data final. Procura a próxima ordem pelo protocolo original, mesmo se as linhas mudarem de posição. Confere novamente o período e a identidade antes de exportar. Mantém o primeiro PDF e os nomes `processo.pdf`, `processo (1).pdf`, `processo (2).pdf`.

A validação do título, processo e protocolo do PDF foi preservada. Documentos diferentes do esperado continuam bloqueados; o ajuste é refazer a consulta, sem aceitar um PDF incorreto para concluir o lote.

**Atualizar a 0.1.4:** feche o avulso e substitua `motor.py` e `robo_desdobramento.py`. Não precisa reinstalar bibliotecas ou alterar preferências. Abra pelo mesmo iniciador.

Verificação desta revisão: seis testes de Chromium local passaram, incluindo a reprodução de título incorreto quando o exportador reutiliza estado da página, consultas independentes para duas/três ordens, lista reordenada, preservação dos arquivos originais, paginação, avanço ao próximo processo, respostas recolhidas e situação ainda em consolidação. A interface foi preservada por comparação AST, assim como os calendários, leitura/classificação e validação de PDFs. A revisão aguarda teste no Sisbajud real.

## PDFs individuais (desde 0.1.4)

Atende à orientação mais recente do usuário: **um PDF original para cada ordem**, com sufixos sequenciais. A primeira ordem usa `número-do-processo.pdf`; a segunda, `número-do-processo (1).pdf`; a terceira, `número-do-processo (2).pdf`.

O documento é salvo e validado antes de analisar os valores. Assim, uma dificuldade de classificação não impede a preservação do PDF daquela ordem. Quando o valor da dívida não aparece na tabela, a rotina tenta abrir os painéis de respostas de consulta do próprio detalhamento. Se ainda não identificar os valores, informa a causa e mantém o PDF salvo. Um valor ausente nunca é convertido em zero.

**Atualizar a 0.1.3:** com o avulso fechado, substitua **`motor.py`** e **`robo_desdobramento.py`**. Não é necessário reinstalar bibliotecas nem alterar preferências. Abra pelo mesmo `iniciar_desdobramento.bat`.

## Primeiro uso

1. Execute `instalar_bibliotecas.bat` na própria pasta. Requer Python 3 e Edge ou Chrome. A instalação cria uma `.venv` própria e não precisa baixar outro navegador do Playwright.
2. Abra `iniciar_desdobramento.bat`.
3. Carregue Excel `.xlsx` com uma coluna **Processo** ou **Número do Processo**, em formato Texto. Aceita CNJ completo com pontuação ou os 20 dígitos. Também aceita CSV. O botão Modelo Excel cria uma planilha em branco.
4. Escolha a pasta de resultados e informe **Data inicial** e **Data final**, obrigatórias, em `DD/MM/AAAA`.
5. Use **Abrir navegador**, faça login e deixe aberta a página `https://sisbajud.cnj.jus.br/ordem-judicial`.
6. Use **Verificar navegador**, selecione a aba e inicie o lote ou os processos selecionados.

A conexão local usa a porta 9223 e o mesmo perfil do robô de relacionamento, permitindo reaproveitar a sessão. O botão Conexão permite mudar a porta. O programa não acessa senhas e mantém o navegador aberto ao terminar.

## Ciclo de consulta

- Seleciona Busca por filtros de pesquisa, clica em Limpar e confirma o campo vazio.
- Abre os calendários do site e seleciona ano, mês e dia das duas datas. Confere o preenchimento, informa o processo e clica em Consultar. Reaplica o período a cada processo.
- Percorre as páginas e reúne todas as ordens daquele processo, conferindo as datas de protocolamento.
- Registra situações diferentes de Respondida, como Consolidando respostas, e continua nas outras ordens.
- Em cada Respondida, abre Ações → Detalhar e confirma processo e protocolo completos, aguardando o carregamento quando necessário.
- Exporta o PDF na nova aba, valida título/processo/protocolo, salva o original com o nome da ordem e fecha apenas a aba do PDF.
- Lê o total Valor bloqueado e a dívida na coluna Valor das linhas de Bloqueio de valores. Se necessário, abre painéis de respostas para tornar essas linhas disponíveis. A dívida repetida nos bancos é considerada uma única vez. Dívidas divergentes exigem conferência.
- Registra a classificação e retorna pela seta ou pelo texto interno Ordens Judiciais. Confere a lista restaurada e, se necessário, reconstrói a consulta com o mesmo processo e período.
- Antes de cada ordem Respondida seguinte, recarrega Ordens Judiciais e consulta novamente o mesmo processo e período. Só depois de terminar todas as ordens do processo clica em Limpar e segue ao próximo número.

Os painéis abertos são cabeçalhos de consulta de respostas. Nenhuma opção de transferência, desbloqueio, depósito, protocolo ou botão Salvar da ordem é acionada.

## Classificações

| Valor bloqueado | Observação |
|---|---|
| R$ 0,00 identificado explicitamente | NEGATIVO |
| R$ 0,01 a R$ 149,99 | IRRISÓRIO |
| A partir de R$ 150,00 e menor que a dívida | PARCIAL |
| Igual ou superior à dívida | INTEGRAL |

Bloqueio superior à dívida recebe INTEGRAL, com excesso informado nos detalhes. Os cálculos usam centavos exatos. Segue a informação do usuário de que não há dívidas menores que R$ 150.

A coluna **Observação** reúne as classificações confirmadas, na ordem da lista, separadas por `/`: por exemplo `NEGATIVO/PARCIAL`. **Resultado** informa quantas ordens foram concluídas e os problemas de cada protocolo. A aba Ordens detalha a sequência, situação, valores e caminho de cada PDF.

Ordens ainda não respondidas não recebem uma classificação artificial nem PDF. Uma classificação que falhou permanece indicada como erro, mesmo que o PDF já tenha sido salvo. O fim do lote distingue conclusão, erros e pendências. Processos repetidos na entrada são consultados uma vez e recebem o mesmo resultado nas linhas correspondentes.

## Arquivos

A pasta escolhida recebe uma subpasta por rodada: `Execucao_001`, `Execucao_002` etc.

- **`número-do-processo.pdf`** — PDF original da primeira ordem.
- **`número-do-processo (1).pdf`**, **`número-do-processo (2).pdf`** etc. — PDFs originais das ordens seguintes, separados, sem união automática.
- **`RESULTADO.xlsx`** — Número do Processo, Observação e Resultado; aba Ordens com os detalhes e caminhos dos documentos.
- **`ENTRADA_CONSULTADA.xlsx`** — cópia dos registros selecionados para a rodada.
- **`estado_execucao.json`** — registro atualizado do andamento para conferência.
- **`PARAMETROS.json`** — período e regra de irrisório utilizados.

O sufixo corresponde à posição da ordem na lista. Se a primeira estiver sem resposta ou falhar antes de gerar PDF, a segunda continua usando `(1)`, mantendo a correspondência com a sequência da aba Ordens. Os PDFs salvos são preservados mesmo se outra ordem falhar; o programa não sobrescreve um arquivo de destino já existente. Cada documento contém apenas a respectiva ordem, tal como exportada pelo Sisbajud.

Os arquivos das versões anteriores permanecem em suas pastas de execução; esta revisão não os reorganiza ou remove. A planilha original nunca é sobrescrita. Exportar Excel permite salvar outra cópia do relatório.

## Retomada

Retomar pendentes reconsulta processos não concluídos, incluindo respostas ainda em consolidação e interrupções. Retomar erros considera apenas processos com erro real. A retomada funciona na sessão atual do aplicativo e cria outra pasta de execução; os documentos anteriores permanecem nos caminhos originais. O tempo continua sem incluir a pausa.

Ao mudar o período depois de executar, use Iniciar lote para consultar todos os processos nas novas datas. A retomada com período diferente é bloqueada. Após fechar o aplicativo, não há importação automática do JSON de andamento nesta versão.

Parada manual, limite do site ou impossibilidade de restaurar a consulta interrompem o lote. Erros de uma ordem são registrados e o programa tenta continuar nas demais com recuperação segura da consulta.

## Verificação e histórico

A versão é avulsa e aguarda teste no Sisbajud real. Os testes locais usam páginas simuladas e requisições interceptadas, sem acesso a processos reais. A validação inclui múltiplas ordens com arquivos originais separados, leitura de painel recolhido, preservação de PDF com classificação pendente, valor zero explícito, ausência de valor sem presumir zero, proteção contra sobrescrita, paginação e avanço ao próximo processo, além de teste gráfico no Windows emulado.

Revisões anteriores: 0.1.1 corrigiu a espera pelos calendários e filtros; 0.1.2 corrigiu a espera pela identidade do detalhamento e o aviso final; 0.1.3 corrigiu o retorno à lista. A 0.1.4 mantém esses ajustes e substitui a união automática por PDFs separados por ordem, conforme orientação mais recente do usuário.

### Integrado 1.3.42

Confirma o nome do juiz com Enter após selecionar todas as contas verdes. Mantém os valores do site, a revisão por ordem e a captura direta do recibo PDF.

### Integrado 1.3.43

Leitura alternativa do juiz pelo texto do cabeçalho, confirmação da sugestão pelo nome exato e abertura seletiva de contas verdes. Painel sem conteúdo para conferir a cor exige conferência manual.

### Integrado 1.3.44

Prioriza Juiz Solicitante da tabela das contas verdes. Confirma o juiz antes de selecionar Ação/Desbloquear valor em todas as contas verdes. Diário, revisão humana e recibos preservados.

### Integrado 1.3.45

OCR local da imagem superior do desdobramento, com seis nomes pré-cadastrados em ocr_juiz.py. Apenas correspondência única permite preparar a ordem. Atualize a pasta completa; novos módulos ocr_juiz.py e diagnostico_juiz.py são necessários.

### Integrado 1.3.46

Detecção da cor verde exibida, com transparência e camadas de fundo. Total irrisório positivo sem conta detectada interrompe com diagnóstico; histórico informa total, classificação e contagem. OCR e ações financeiras preservados.

### Integrado 1.3.47

Campo Ação suporta Material listbox e host único sem nome acessível dentro da conta verde. Ambiguidade, finalidade diferente ou painel filho não permitem seleção.

### Integrado 1.3.48

Encaminha para aprovação humana final no Sisbajud, sem janela intermediária. Nunca clica Aprovar Protocolo. Salva recibo; se a etapa de aprovação não for identificada, preserva o PDF e para antes de novos protocolos. Motor legado sem encaminhar_aprovacao continua exigindo revisar.

### Integrado 1.3.49

Não consulta o campo de senha. Aguarda Confirmar habilitado pelo site; desabilitado por dez segundos interrompe sem clique. Aprovar Protocolo continua reservado ao humano. Rascunhos registrados não são reenviados.

### Integrado 1.3.50

RASCUNHO_SALVO fica pendente e não impede outras ordens/processos. O registro é preservado, sem reenvio, novo desdobramento ou recibo fictício. Estados incertos conservam as proteções anteriores.

### Integrado 1.3.51

Registra ocorrências locais e segue após recuperar a consulta. Reavalia comandos e dados de rascunhos; não repete tentativas de confirmação incertas. Depois do PDF validado: Valor desbloqueado | Recibo Salvo | Pendente de conferência. Aprovar Protocolo permanece humano.

### Integrado 1.3.52

A leitura do juiz não depende mais dos seis nomes cadastrados anteriormente. Usa o campo Juiz Solicitante da própria ordem e OCR local como alternativa, com seleção obrigatória de uma sugestão oficial correspondente no Sisbajud. Preserva acentos no nome e normaliza acentos/espaços/apóstrofos na comparação. Nomes de teste ficam exclusivamente em tests/nomes_teste.py, sem uso na execução. Falhas mantêm valor/classificação conhecidos na planilha e não interrompem todo o lote. Aprovar Protocolo permanece humano. Atualize a pasta completa; nenhuma dependência nova.

### Integrado 1.3.53

Cadastro editável de juízes em Configurações (seis nomes iniciais), transferência habilitada para parcial/integral sem excesso com conta judicial fixa 1897, textos curtos e cores por maior classificação. Excesso é azul e nunca é transferido automaticamente. Resultado da operação fica na coluna Resultado; Observação mantém as classificações. Conta judicial e sugestão do juiz precisam ser confirmadas no site. Recibo existente é recuperado sem repetir operação. Aprovação final humana preservada. Fluxo integrado usa servico.py com rotina_integrada=True; o motor avulso Resultado 0.1.7 permanece preservado. Nenhuma dependência nova.

### Integrado 1.3.54

Corrige o sufixo protocolizado por usado no cabeçalho real, preservando protocolado por. A leitura nativa volta a extrair apenas o juiz e a conferir com o cadastro. OCR analisa cada recorte separadamente e, se necessário, repete na faixa superior. Cinco estruturas reais recebidas reproduzidas em página local e 20 testes direcionados aprovados. Cadastro, diário e operações financeiras preservados.

### Integrado 1.3.55

Desbloqueios da 1.3.54 aprovados pelo usuário. Transferência agora reconhece a janela Dados para Depósito Judicial (Transferência), preenche Agência para depósito com 1897, confirma dentro dela e aguarda Protocolar ativo. Não repete Salvar após a confirmação já ter salvo a minuta. Mantém diário antes de confirmar e não repete respostas incertas. Número 1897 é agência; a chave interna anterior do plano permanece compatível com os registros existentes.

### Integrado 1.3.56

Agência 1897 digitada tecla a tecla no input do campo Material correspondente, com conferência antes/depois de Tab. Histórico de controle visível: HISTORICO_DESDOBRAMENTO.json na raiz da pasta de resultados. Com o robô parado, exclua esse arquivo e use Iniciar lote para repetir uma rodada após cancelar as ordens no site. O histórico global anterior não é importado para esta rodada autorizada. Mantém lista de juízes e PDFs anteriores.

### Integrado 1.3.57

Com Desbloqueio/Transferência selecionados, escolhe Cancelar em cada resposta atual 98 Não-Resposta, antes de salvar/protocolar. Somente Resultado continua sem ações; excesso nunca é alterado. Negativos e categorias sem função de valor selecionada podem ter apenas cancelamento administrativo, com o PDF original preservado e recibo auxiliar em recibos_cancelamento. Mantém agência 1897, textos, cores, histórico removível e aprovação final humana.

## Versão 1.3.58

Se Protocolar continuar indisponível após confirmar a agência, repete Salvar quando habilitado. Confirma o depósito reaberto com 1897 sem redigitar e aguarda Protocolar ativo. Limite de dois cliques em Salvar; preserva o diário e não repete o protocolo. Validação real pendente.
