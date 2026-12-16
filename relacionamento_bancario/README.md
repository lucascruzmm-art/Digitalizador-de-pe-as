# Relacionamento bancário — relatórios Excel

## Relacionamento: pausa imediata, mesma pasta, três relatórios e Proporção — 1.3.99

No relacionamento, Pausar e o canto superior esquerdo do mouse interrompem a consulta atual. Continuar retoma esse processo e os seguintes na mesma pasta. Resultados concluídos e PDFs são preservados; não consulta novamente os concluídos. Parar encerra a pausa; Iniciar lote começa uma nova execução em outra pasta. As outras funções mantêm seu controle de pausa aprovado.

A pausa é cooperativa: o sinal é imediato e impede iniciar a próxima ação assim que observado. Esperas por elementos e pela certidão verificam o sinal em intervalos curtos; uma chamada de navegador já enviada pode concluir antes de retornar. O processo interrompido fica PAUSADO, sem ser contado como consulta concluída ou erro técnico. Ao continuar, reconstrói a pesquisa na aba escolhida para retomar o documento atual.

Os únicos relatórios XLSX automáticos da execução são RESULTADO_COM RELACIONAMENTO.xlsx, RESULTADO_SEM RELACIONAMENTO.xlsx e RESULTADO_TOTAL.xlsx. O total inclui pendentes, não aptos e erros; as duas partições contêm somente resultados confirmados. Mantém as abas Resultado e Detalhes, documentos como texto e arquivos individuais de controle. Não apaga arquivos de execuções antigas.

Proporção aparece na barra superior da lista e calcula 100 × quantidade SEM RELACIONAMENTO ÷ total de processos da lista, incluindo os ainda pendentes e não aptos no denominador. Lista vazia mostra 0,00%. Atualiza após consulta, carga e remoção. No avulso, aparece no resumo superior.

Verificados 100 testes unitários do componente, o script dos três XLSX, 13 testes do sinal compartilhado e cinco scripts de interface. Incluem pausa por botão/mouse, retomada na mesma pasta, preservação do registro, novo início em outra pasta e proporção em tela menor. O limite permanece vinte tentativas, com intervalos de três segundos. Validação no Sisbajud real pendente; históricos e referência aprovada 1.3.96 preservados.



## Relacionamento: máximo de 20 tentativas — 1.3.98

O relacionamento passa de 100 para 20 tentativas no total por processo, incluindo a primeira. Mantém três segundos entre tentativas (no máximo 19 intervalos). Aceita sucesso na vigésima tentativa. Após vinte falhas, registra LIMITE DE TENTATIVAS com o último motivo e segue para a próxima linha, reiniciando o contador. Erros cadastrais já classificados para seguir imediatamente mantêm esse comportamento.


Na versão integrada 1.3.84 / módulo 0.1.11, todos os relatórios da execução são salvos em XLSX, incluindo RESULTADO_GERAL.xlsx, SEM_RELACIONAMENTO.xlsx e Processos_pendentes.xlsx. Os arquivos RESULTADO.xlsx e ENTRADA_CONSULTADA.xlsx continuam disponíveis. Números de processo e documentos são preservados como texto, incluindo zeros à esquerda. O botão Modelo foi retirado do integrado, do layout compacto e do avulso.

Históricos antigos em CSV e registros individuais continuam compatíveis. Também é possível retomar usando RESULTADO_GERAL.xlsx. Os arquivos antigos não são apagados nem convertidos automaticamente. O registro individual durável e os checkpoints de relatórios mantêm o funcionamento existente.

# Verificar relacionamento bancário — avulso 0.1.10 / integrado 1.3.70

## Nome das certidões — integrado 1.3.70 / avulso 0.1.10

As novas certidões de **SEM RELACIONAMENTO** usam apenas o número do processo, por exemplo **1506296-66.2022.8.26.0090.pdf**, na pasta da execução. O nome independe do título interno do PDF ou da sugestão do navegador. O histórico registra o caminho completo do arquivo final.

Na importação de históricos, também aceita nomes antigos `CERTIDAO_...` ou `CERTIDÃO_...`, com CNJ numérico ou pontuado. Valida o documento e cria a cópia da nova execução com o nome padronizado; conserva o arquivo original. Conteúdo/validação da certidão e regras de consulta permanecem.

## Pausar, continuar, emergência e aviso de conclusão — 1.3.68

No integrado, o antigo Retomar lote passa a ser **Pausar / Continuar**. Ao pausar, o robô termina e registra o processo atual, suspende antes do próximo e mostra qual será o seguinte. Iniciar lote e Executar seleção ficam desabilitados durante a pausa. **Parar** mantém a solicitação de interrupção; após uma interrupção, Continuar oferece repetir o último processo ou seguir ao próximo. **Repetir erros** continua disponível para novas tentativas dos casos com ocorrência. Executar seleção também aceita várias linhas no SAJ.

Mover o mouse para o **canto superior esquerdo da tela principal** solicita parada de emergência, mesmo com outra janela em primeiro plano. Os motores respeitam o sinal nos seus pontos de verificação; operações já em andamento precisam devolver o controle. Depois do encerramento, uma janela oferece **Iniciar lote do começo** ou **Continuar...**; ao continuar, escolha **Repetir último processo** ou **Seguir para o próximo**. O fail-safe original do PyAutoGUI permanece ativo no SAJ.

Ao terminar a lista da execução, aparece **Lote concluído**, centralizado e sobreposto às outras janelas do Windows, até clicar em OK. O aviso orienta conferir os resultados e ocorrências. Pausa, emergência, interrupção e impossibilidade de continuar não geram aviso de conclusão. As funções de SAJ, relacionamento e desdobramento usam os mesmos controles.

Iniciar lote do começo percorre toda a lista carregada. Continuar uma pausa conserva o lote e o avanço; Repetir erros conserva o tratamento próprio de erros. Ao repetir explicitamente o último processo, o SAJ prepara novamente suas ações e o relacionamento consulta novamente esse documento, preservando os históricos das demais linhas. O desdobramento continua aplicando seu histórico de ordens e os comandos disponíveis na página. Os dados/configurações do lote pausado precisam permanecer compatíveis; use Parar para encerrar a pausa antes de conferir outra lista ou iniciar outro lote.

Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.68**. A referência aprovada continua sendo a 1.3.65; esta revisão aguarda validação em uso real. [Validação e detalhes](../docs/VALIDACAO_1_3_68.md). Registros anteriores abaixo.

## Relacionamento: lotes grandes e retomada — 1.3.67

Cada resultado é confirmado em um **registro individual recuperável**, antes de seguir ao próximo processo. O Excel/CSV consolidado é atualizado **a cada 20 resultados ou 60 segundos**, além da parada e do encerramento. Um temporizador atualiza o relatório durante consultas demoradas. A interface recebe somente as linhas alteradas e mantém os contadores por índices; seleção e barras foram preservadas.

Se o Excel estiver ocupado, o robô anota que o relatório está pendente, mantém os resultados no registro individual e continua as consultas. Tenta atualizar o relatório novamente no intervalo e ao finalizar. Se o próprio registro individual não puder ser gravado, interrompe com o motivo indicado no Histórico, pois não há como preservar o progresso.

Após um encerramento inesperado, selecione **a mesma planilha e a mesma pasta de resultados**, clique em **Conferir planilha**, verifique a conexão e use **Retomar lote** ou **Retomar erros**. A última execução pendente correspondente é recuperada, inclusive os resultados posteriores ao último Excel. **Iniciar lote** inicia uma nova consulta. Históricos CSV anteriores continuam compatíveis. No avulso, a recuperação ocorre ao carregar a planilha; use Executar pendentes para continuar. Para uma nova rodada no avulso, remova os históricos selecionados no botão Históricos.

Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.67**. Mantém as regras do Sisbajud, correção do zero à esquerda e demais motores. Testes com 5.000 resultados simulados e 1.000 PDFs fictícios; validação desta revisão em uso real pendente. A referência aprovada continua sendo a **1.3.65**. [Validação e detalhes](../docs/VALIDACAO_1_3_67.md). Registros anteriores abaixo.

## Restauração de zero à esquerda — 1.3.66

Na conferência da planilha de relacionamento, um **CPF com 10 dígitos** ou **CNPJ com 13 dígitos** recebe **um zero à esquerda** quando os dois dígitos verificadores do documento completo conferem. A mesma regra vale ao editar Documento e na revalidação antes de consultar. O número corrigido aparece na lista e nos novos relatórios e é usado na consulta; o valor recebido fica registrado nos detalhes. Funciona no integrado e no avulso, para Excel e CSV.

Se o candidato não conferir, a linha continua **NÃO APTO** e é ignorada. Outros tamanhos, sinais e notação científica em texto não recebem preenchimento automático. Documentos que já têm 11/14 dígitos mantêm o tratamento anterior; um processo inválido ou numérico no Excel continua exigindo correção própria. O arquivo Excel/CSV de origem fica intacto, e os históricos existentes são preservados.

Atualize a **pasta completa**, abra **iniciar.bat na raiz**, confira **Versão 1.3.66** e clique em **Conferir planilha** para recarregar os documentos. A **1.3.65 permanece como referência aprovada**; esta alteração aguarda validação em uso. [Validação e detalhes](../docs/VALIDACAO_1_3_66.md). Registros anteriores abaixo.

## CPF/CNPJ inexistente na Receita Federal — 1.3.65

Quando o Sisbajud informar que o **CPF/CNPJ é inexistente na base de dados da Receita Federal**, o robô registra **CPF/CNPJ INEXISTENTE**, preserva a mensagem original nos detalhes e **segue ao próximo processo, sem repetir a consulta**. A ocorrência entra no contador de erros e em Retomar erros. Não gera certidão nem registra SEM RELACIONAMENTO, porque não houve consulta concluída do documento.

O aviso de **situação cadastral não regular/ativa** continua apenas informativo e permite concluir a consulta, conforme a 1.3.64. Mantém erros de CPF/CNPJ inválido e cadastro/RFB, 3 segundos/20 tentativas para falhas temporárias, históricos, exibição adaptável e demais motores.

A alteração é compartilhada pelo integrado e pelo avulso. Atualize a **pasta completa**, abra **iniciar.bat na raiz** e confira **Versão 1.3.65**. [Validação e detalhes](../docs/VALIDACAO_1_3_65.md). Registros anteriores abaixo.

## Situação cadastral informativa — 1.3.64

O aviso **“CPF/CNPJ informado não está com a situação cadastral regular/ativo na Receita Federal”** é informativo. O robô dispensa o aviso quando houver botão de fechamento identificado e **continua a mesma consulta até ler a quantidade de relacionamentos**, independentemente da cor do painel. Esse aviso também é reconhecido em alerta nativo e não aparece como erro, pendência ou observação na planilha de resultados.

Com quantidade positiva, registra **COM RELACIONAMENTO**. Com zero, segue a geração/validação da certidão e registra **SEM RELACIONAMENTO**. O aviso sozinho não comprova qualquer resultado. Erro real de cadastro/RFB, CPF/CNPJ inválido e excesso de requisições continuam com seus tratamentos próprios; as tentativas temporárias permanecem em **3 segundos / 20 tentativas por processo**.

A correção é compartilhada pelo integrado e pelo avulso. Exibição adaptável, históricos, juntada NEGATIVO 938 e demais motores foram preservados. As propostas da auditoria de continuidade e “Todas as pendências” não foram implementadas nesta revisão.

Atualize a **pasta completa** e abra **iniciar.bat** na raiz. Confira **Versão 1.3.64** no topo. [Validação e detalhes](../docs/VALIDACAO_1_3_64.md). Registros de versões anteriores abaixo.

## Relacionamento: ocorrências, tentativas e exibição — 1.3.63

- **Erro de cadastro na RFB/Receita Federal** e **CPF/CNPJ inválido apontado pelo Sisbajud:** registra a ocorrência e a mensagem original e segue ao próximo processo, sem repetir esse documento.
- Outros avisos, excesso de requisições, demora/ausência de tabela ou quantidade não reconhecida: **3 segundos** entre tentativas, até **20 tentativas no total por processo**, incluindo a primeira. Uma resposta válida na vigésima é aceita. Após a vigésima falha, registra **LIMITE DE TENTATIVAS**, com o último erro, e continua. O contador reinicia no próximo processo. Falhas temporárias ao reconstruir a pesquisa também consomem o limite.
- Resultados dessas falhas não são SEM RELACIONAMENTO e não geram certidão negativa. Continuam disponíveis na aba Detalhes/CSV, no contador de erros e em Retomar erros.
- Os painéis do **integrado — SAJ, desdobramento e relacionamento —** agora usam a apresentação compacta nas janelas baixas ou com escala maior: no SAJ, os cartões viram um resumo em linha; nos painéis Sisbajud, conexão e seletor ficam juntos. Os comandos ocupam uma faixa menor. A lista e suas barras vertical/horizontal continuam acessíveis; em janela maior, voltam os cartões completos. Seleção, aba e dados permanecem.

Parar continua disponível durante a espera. A saída da rotina, login expirado ou impossibilidade de reconstruir uma pesquisa vazia continuam interrompendo a execução quando não há como seguir. A atualização não apaga históricos, preserva a edição dos documentos e mantém **NEGATIVO → 938** na juntada. Atualize a **pasta completa**. Testes usam páginas fictícias; validação em uso real pendente. As regras acima prevalecem sobre os registros históricos abaixo.


## Relacionamento: entrada flexível e edição — 1.3.61

A referência aprovada passa a ser a **1.3.60**, incluindo a exibição adaptável, conforme aprovação do usuário. A 1.3.61 acrescenta as alterações do relacionamento:

- Mantém os cabeçalhos **Processo / Número do Processo** e **Documento**.
- Carrega todas as linhas preenchidas, mesmo quando um documento tem quantidade inadequada de dígitos, está vazio ou contém um valor não utilizável. A linha fica como **NÃO APTO**, com o motivo no Resultado/Detalhes, e não é enviada à consulta. As linhas válidas continuam.
- Aceita células numéricas de Documento sem rejeitar a planilha inteira. Não inventa zeros à esquerda: valores curtos ou longos ficam para correção. Mantém a exigência de CPF completo com 11 dígitos ou CNPJ completo com 14 dígitos para consultar, sem acrescentar validação matemática nova. Um processo numérico no Excel fica pendente de confirmação como texto, pois pode ter perdido precisão.
- **Processo e Documento editáveis** na interface integrada e na avulsa: dois cliques ou F2 na célula; Enter/Tab salva, Esc cancela. Após corrigir, a linha é reavaliada e volta a PENDENTE se estiver apta.
- As alterações valem na sessão e nos relatórios novos; o arquivo de entrada permanece intacto. Uma alteração efetiva reinicia os resultados dos processos afetados e a retomada do lote, evitando reaproveitar histórico de dados anteriores. Confirmar uma célula sem mudança preserva seu resultado.

Mantém a regra de múltiplos executados: a seleção de uma linha não permite consultar separadamente um documento de processo com documentos distintos. As linhas inaptas continuam identificadas individualmente no relatório. Histórico do desdobramento e suas rotinas financeiras permanecem preservados.

24 testes de entrada/serviço/consulta com dados fictícios e verificações da interface Windows emulada, incluindo edição no integrado/avulso e regressão de seleção, consulta e retomada. Validação desta revisão no Sisbajud real pendente. Atualize a **pasta completa**.

Detalhes em [../docs/VALIDACAO_1_3_61.md](../docs/VALIDACAO_1_3_61.md). As seções abaixo são registros das versões anteriores.

Motor compartilhado pelo avulso e pela função Verificar relacionamento do principal. A consulta original foi validada pelo usuário; a revisão de retentativas 0.1.1 / 1.3.37 foi validada pelo usuário. A revisão 0.1.2 / 1.3.38 fixa a pausa em 5 segundos e aguarda teste deste ajuste.

## Atualização: avisos e excesso de requisições

Fecha avisos com botão seguro e consulta o mesmo documento novamente até obter resposta numérica. Reconstrói uma minuta vazia antes de repetir. Cada nova tentativa por erro temporário usa pausa fixa de 3 segundos, até 20 tentativas no total por processo. RFB e CPF/CNPJ inválidos não são repetidos. Ao esgotar o limite, anota e segue. Parar interrompe inclusive durante a espera. O rodapé e o Histórico informam a etapa. Alertas sem resposta nunca geram SEM RELACIONAMENTO. A geração e validação da certidão continuam obrigatórias quando a quantidade é zero. Perguntas desconhecidas não são aceitas. Não há troca de sessão nem consultas em paralelo.

## Primeiro teste no Windows

1. Baixe o pacote avulso ou o repositório completo, extraia o ZIP e abra a pasta `relacionamento_bancario`.
2. Execute **instalar_bibliotecas.bat** uma vez. É necessário Python instalado. As dependências ficam numa `.venv` própria, sem modificar as bibliotecas do robô principal. Não é preciso executar `playwright install`: o programa utiliza o Edge ou Chrome instalado.
3. Abra **iniciar_relacionamento.bat**.
4. Clique em **Abrir navegador**. Na primeira utilização, faça o login no Sisbajud nesse navegador e deixe a página **Minutas Pendentes** aberta.
5. Clique em **Verificar navegador**. Se houver mais de uma aba elegível, selecione a correta na lista.
6. Carregue o Excel, escolha a pasta dos resultados, selecione um processo na tabela e clique em **Executar selecionados**. Depois de validar, use **Iniciar lote** para consultar todos.

O navegador aberto pelo programa usa um perfil próprio, que mantém sua sessão entre as execuções. Um Edge/Chrome aberto normalmente, mesmo já autenticado, não pode ser conectado automaticamente pelo Playwright sem a conexão local habilitada. Por isso, no primeiro uso entre no Sisbajud pela janela aberta pelo botão do robô. O login é feito por você no próprio navegador, e a sessão fica nesse perfil local. O navegador permanece aberto ao terminar ou ao fechar a interface.

Se você já usa um navegador preparado para conexão local, pode informar sua porta em **Conexão**. O padrão é 9223, somente no próprio computador.

## Planilha de entrada

Use `.xlsx` (ou `.csv`), com duas colunas:

| Número do Processo | Documento |
|---|---|
| Número CNJ completo | CPF completo ou CNPJ completo do executado |

**Processo e Documento devem ser células de Texto**, para preservar os 20 dígitos do processo e zeros à esquerda. O botão **Modelo Excel** cria uma planilha com as células já formatadas como Texto. `Processo`, `Número do Processo`, `CPF`, `CNPJ`, `CPF/CNPJ`, `CPF/CNPJ do executado` e `Documento do executado` são reconhecidos como alternativas dos cabeçalhos.

O CPF é consultado integralmente; o CNPJ completo da planilha é consultado pela raiz de oito dígitos. A saída conserva o documento original informado. A planilha de entrada não é modificada.

Linhas repetidas do mesmo processo/documento são consultadas uma vez e recebem o mesmo resultado. Um processo com documentos diferentes continua marcado como **MULTIPLOS_EXECUTADOS**, sem consulta automática: essa é a regra do motor recebido. Selecionar só uma das linhas não contorna essa regra.

## Fluxo executado

- Minutas Pendentes → Nova. Se houver o aviso específico de ordens sem desdobramento após cinco dias, responde Não e confirma o fechamento.
- Preenche o documento, confere os dígitos e adiciona o executado à minuta de consulta.
- Lê a quantidade de relacionamentos. Maior que zero: COM RELACIONAMENTO.
- Quantidade zero: Ações → Gerar Certidão de Impossibilidade de Protocolo → nova aba PDF. Captura os bytes do PDF diretamente pelo navegador, confere o tipo, o título e a correspondência com CPF/raiz do CNPJ.
- Retira o executado da minuta temporária, salva a certidão com o número completo do processo e só então registra SEM RELACIONAMENTO.
- Confirma a minuta vazia antes da próxima consulta. Não salva nem protocola ordens judiciais.

Se a aba estiver na tela de cadastro ao iniciar outra rodada, o programa só volta às Minutas Pendentes quando confirmar tabela e campo vazios. Dados já presentes não são excluídos para liberar o início do lote.

## Onde ficam os resultados

Dentro da pasta escolhida, cada execução cria `Execucao_001`, `Execucao_002` e assim por diante:

- **RESULTADO.xlsx**: primeira aba com **Número do Processo | Documento | Resultado**. A terceira coluna recebe COM RELACIONAMENTO ou SEM RELACIONAMENTO. Casos não concluídos ficam PENDENTE ou com o motivo de erro/conferência; nunca são convertidos em negativos.
- **Aba Detalhes** do Excel: linha de origem, quantidade, motivo técnico/caminho do PDF e horário.
- **Número completo do processo.pdf**: certidão validada dos casos sem relacionamento.
- **RESULTADO_GERAL.xlsx**: relatório técnico usado na retomada, incluindo documento e caminho das certidões.
- **SEM_RELACIONAMENTO.xlsx**: relação dos negativos concluídos.
- **Processos_pendentes.xlsx**: processos elegíveis ainda não concluídos.
- **ENTRADA_CONSULTADA.xlsx**: cópia de trabalho da seleção consultada.

O Excel é atualizado após os resultados. **Exportar Excel** permite salvar outra cópia. **Abrir resultados** abre a pasta da execução mais recente. Em uma execução apenas dos selecionados, o Excel conserva também as demais linhas da entrada; as não consultadas continuam pendentes ou conservam resultados obtidos nessa mesma sessão.

## Parada, erros e retomada

**Parar** solicita interrupção cooperativa: algumas operações do site precisam terminar ou atingir seu prazo antes de o motor parar. O navegador fica aberto.

Erros de cadastro/RFB e CPF/CNPJ inválidos são registrados e pulados. Indisponibilidade, excesso de requisições ou falta de resposta numérica permitem até 20 tentativas por processo, com pausas fixas de 3 segundos; ao esgotar, registra a ocorrência e segue. Documento truncado, PDF incorreto e erros técnicos não viram SEM RELACIONAMENTO. Saída da rotina, login não confirmado ou recuperação com dados inesperados interrompem a consulta.

**Retomar pendentes** consulta os casos ainda não concluídos na lista atual, em outra pasta de execução. Depois de fechar/reabrir o programa, carregue a entrada e selecione os **Históricos (opcional)**: relatórios RESULTADO_GERAL.xlsx do mesmo lote, conferidos por você. O motor aproveita sucessos anteriores, valida/copia suas certidões para a pasta nova e consulta o restante. Novos relatórios também conferem se o documento corresponde ao da entrada. O suporte aos relatórios antigos do motor recebido foi mantido; use-os somente quando tiver conferido que pertencem ao mesmo lote/documentos.

## Origem e verificação

O arquivo recebido está preservado, sem alterações, em `original/sisbajud_core_recebido.py`. SHA256: `0faf1a72c483acab121e290efcecfc4cd22803d595249a96286bad9210b38239`.

A adaptação conserva o fluxo de consulta/certidão e acrescenta a interface, Excel, conexão local ao navegador e relatórios. No core foram ajustados aliases de cabeçalho, callback de resultados, documento no relatório para retomada, cancelamento cooperativo e fechamento do arquivo na conferência do PDF.

Nesta revisão passaram **10 testes focados**; a revisão anterior passou 26 testes automatizados, com Chromium e páginas simuladas, além do teste da interface com Tk real no Linux e no Windows emulado. Foram verificados: CPF/CNPJ com zeros, raiz, classificação, PDF válido, certidão de outro documento recusada, Excel, múltiplos executados, retomada, cancelamento, RFB, limite de consultas e conexão/desconexão sem fechar o navegador. **Ainda falta o teste na sua sessão real do Sisbajud.**

Testes de desenvolvimento: `python -m unittest discover -s tests -v`. Os testes de navegador usam `/usr/bin/chromium` num ambiente Linux e interceptam as requisições do site. Teste gráfico: `python tests/test_interface.py`, com display disponível.
