# ROB-STJ2 — v0.13.0 experimental

Migração gradual para Playwright. O [ROB-STJSP v0.8.48 validado](https://github.com/gumaciel2024-glitch/ROB-STJSP/tree/4467a123969185315bb057146878d6601c2db635) permanece intacto. Esta versão testa o preenchimento de uma linha, podendo consultar o executado, mas NÃO salva minutas ou protocola. Os módulos planilha.py e relatorio.py foram copiados da versão estável para reutilização futura.

## Instalação Windows
Extraia o ZIP em uma pasta separada. Execute INSTALAR.bat (Python e Edge instalados), depois INICIAR.bat. Não precisa calibrar imagens. O Playwright abre uma sessão própria do Edge, sem perfil permanente, sem porta de depuração externa e sem exportar estado de autenticação. Faça login manualmente, conforme as políticas do Tribunal. Se a política impedir o navegador automatizado, interrompa e consulte a TI; não contorne restrições.

## Uso atual
1. Abra Edge e faça login manualmente.
2. Na lista de minutas, clique Iniciar mapeamento completo.
3. No Edge, navegue manualmente pelo cadastro autorizado, clicando nos controles e opções; não salve nem protocole.
4. Retorne ao aplicativo e clique Finalizar mapeamento. Revise Mapa_completo_*.json antes de compartilhar.
5. Para testar automaticamente, carregue a planilha, escolha a linha e clique Testar todos os campos (sem salvar).

Referências: https://playwright.dev/python/docs/browsers e https://playwright.dev/python/docs/locators.

## Diagnóstico de abas
v0.9.1: diagnóstico de abas após autenticação manual, atualização dos eventos do navegador e distinção entre zero e múltiplas abas oficiais. Exibe somente domínio e contagens, nunca caminho, parâmetros de URL, título da aba ou credenciais. Se houver várias abas oficiais, aceita somente uma visível; caso ambíguo, solicita fechar as demais. Mantido domínio oficial estrito e diagnóstico somente leitura. Teste local pendente.

## Teste de pesquisa do magistrado
v0.9.7: teste de pesquisa do magistrado isolado do campo Número do processo; identificação por placeholder exato, confirmação de cadastro, visibilidade, edição e foco; digitação sequencial com eventos de teclado pelo Playwright e conferência do texto. Diagnóstico por etapa, contagem de opções visíveis com texto exato, sem registrar nome ou dados processuais. Não seleciona opções nem salva ou protocola. A falha da v0.9.6 foi informada pelo operador; causa exata ainda não confirmada. Teste presencial pendente. Histórico intermediário: v0.9.2 clique em Nova, v0.9.3 inventário estrutural, v0.9.4 identificação por foco, v0.9.5 seletores completos, v0.9.6 importação Excel e teste inicial de pesquisa.

## Localização avançada do magistrado
v0.9.8: log da v0.9.7 confirmou TimeoutError na localização do magistrado. Novo reconhecimento por atributos e rótulos normalizados, com inspeção de frames oficiais e contagem do caminho estrutural previamente mapeado. Caminho estrutural isolado não autoriza preenchimento. Edge ativado antes da busca; campo único, visível, editável e foco confirmado antes da digitação. Não seleciona magistrado nem salva minuta. Causa específica do timeout ainda pendente de confirmação presencial. Sem novas dependências.

## Seleção do magistrado
v0.9.9: operador confirmou na v0.9.8 a localização do magistrado, foco, digitação e uma opção de texto exato visível. Implementada seleção da opção exata, única, visível, com estrutura DOM selecionável, validação antes de clique único e diagnóstico de retenção do nome após clique. A retenção isolada não comprova seleção; operador deve confirmar visualmente a escolha e disponibilidade de Vara/Juízo. Se a estrutura da opção não for reconhecida, interrompe sem clicar. Nenhum salvamento ou protocolo. Teste presencial pendente.

## Teste integrado de cadastro
v0.10.0: teste integrado de uma linha válida da planilha, com abertura de Nova quando disponível, pesquisa e seleção do magistrado, tentativa de seleção Vara/Juízo 76834, número CNJ, natureza Execução fiscal, exequente, CPF/CNPJ e valor da CDA. Usa correspondência semântica única e conferência dos valores digitados, inclusive máscaras. Se o valor não estiver editável/identificado, tenta Incluir uma única vez para consultar o executado após confirmação inicial do operador. Não clica Aplicar, Salvar ou Protocolar. Interrompe em campo ambíguo ou falha e registra etapas concluídas sem valores processuais. Os seletores dos demais campos e opções ainda não estão validados presencialmente; a lista fechada não comprova por si só a seleção correta. Testar em ambiente autorizado, cadastro vazio, conferir todos os campos e não repetir sobre o mesmo cadastro parcialmente preenchido.

Abra Edge, faça login, carregue a planilha, selecione a linha e clique Testar todos os campos (sem salvar). Confirme o aviso e confira o cadastro e o log.

## Captura por clique
v0.10.1: os arquivos da v0.10.0 mostraram seis associações equivocadas ao mesmo campo Juiz solicitante. Substituída a captura por foco anterior por captura de novo clique real no DOM, armada pelo operador, com espera de até 20 segundos e rejeição de caminhos duplicados ou rótulos genéricos incompatíveis. Novo arquivo Campos_identificados_v0101.json, sem valores de campos. O teste integrado permanece disponível, sem Aplicar, Salvar ou Protocolar; não houve log de execução integrado para avaliar sua falha ou sucesso. Teste presencial pendente.
Selecione o nome do campo no robô, clique Capturar próximo clique no campo e, no Edge, clique no próprio campo. Repita conforme necessário.

## Ajuste de Vara/Juízo
v0.10.2: operador validou pesquisa e seleção do magistrado na v0.10.1; teste integrado parou em Vara/Juízo por controle não identificado unicamente. Busca ampliada para componentes personalizados com rótulos normalizados, associação por aria-labelledby e deduplicação de controles aninhados. Espera pelo seletor e pesquisa dinâmica do código 76834; diagnóstico registra apenas contagens e rótulos genéricos. Captura manual ampliada para controles clicáveis, arquivo Campos_identificados_v0102.json. O fluxo integrado permanece disponível, sem Aplicar, Salvar ou Protocolar. Teste presencial pendente; não há confirmação da estrutura efetiva do seletor Vara/Juízo.

## Referências dos seletores
v0.10.3: incorporadas referências estruturais capturadas pelo operador na v0.10.2 para os controles Vara/Juízo e Natureza da ação, com verificação de unicidade, visibilidade, habilitação e tipo de componente antes de clicar. Referência anterior do campo de pesquisa dinâmico de Vara/Juízo usada como alternativa. Os caminhos de CPF/CNPJ, exequente e valor ainda não autorizam preenchimento isoladamente. Teste integrado mantido; sem Aplicar, Salvar ou Protocolar. Teste presencial pendente.

## Mapeamento contínuo
v0.11.0: operador confirmou seleção da Vara/Juízo na v0.10.3. Interface reduzida a Abrir Edge, Carregar planilha, Iniciar/Finalizar mapeamento completo e Testar todos os campos (sem salvar), além da escolha de linha. Novo gravador contínuo em uma aba oficial: registra cliques reais em controles reconhecidos e inventários estruturais de elementos visíveis, com atualização periódica e gravação atômica de um único JSON na pasta Mapeamentos. Não registra valores, teclas, HTML bruto, URLs completas ou credenciais. Não executa cliques no modo de mapeamento. Use cadastro de teste autorizado, não salve, não aplique ordem nem protocole. Controles não reconhecidos, transições rápidas, recarregamentos e novas abas podem não ser capturados; mapeamento não equivale a validação funcional. Teste integrado preservado, sem Aplicar, Salvar ou Protocolar. Teste presencial pendente.

## Consolidação do mapa
v0.11.1: mapeamento contínuo da v0.11.0 recebido com 14 cliques e 15 inventários. Consolidou referências estruturais de exequente, CPF/CNPJ e CDA com mapas previamente identificados pelo operador, e alternativa estrutural para Incluir. Quando falta evidência semântica, destaca o elemento e solicita confirmação visual antes de preencher ou clicar. O teste integrado realiza Incluir uma vez; janela de diálogo reconhecida interrompe para revisão. Natureza continua por correspondência exata de Execução fiscal. Não reproduz cliques por posição de opções, nem clica Aplicar, Salvar ou Protocolar. Interface de quatro botões mantida. Mapeamento original não publicado. Teste presencial pendente.

## Fluxo direto
v0.11.2: fluxo de seleção simplificado com os caminhos mapeados de Vara/Juízo e Natureza, sem busca repetida de controles genéricos. Pesquisa da Vara identificada pela diferença de inputs visíveis/editáveis antes e depois de abrir o seletor, com digitação sequencial e conferência. Opção recém-aberta deve corresponder exatamente a 76834 ou código seguido de hífen e descrição, ou Execução fiscal; clique único e conferência do texto exibido. Revisado preenchimento.py do ROB-STJSP v0.8.48 (4467a123969185315bb057146878d6601c2db635), reaproveitados ordem operacional e rótulos de acessibilidade de exequente, documento e valor global. Confirmações visuais de campos sem rótulo permanecem como alternativa; não se presume seleção pelo índice. Teste integrado sem Aplicar, Salvar ou Protocolar; teste Windows pendente.

## Digitação no seletor ativo
v0.11.3: operador informou que Vara/Juízo requer digitação de 76834 após abrir o controle, sem sugestões iniciais. O log da v0.11.2 confirmou clique mas nenhum input novo ou opção correspondente. A pesquisa passa a usar eventos de teclado do Playwright no controle ativo, inclusive input reutilizado ou componente com tratamento de teclado, desde que foco e associação ao seletor sejam confirmados; alternativa de input recém-visível único. Interrompe se foco incompatível, sem digitar em campo arbitrário. Mantém seleção exata e conferência. Magistrado e Natureza permanecem por opções; demais campos por digitação. Sem Aplicar, Salvar ou Protocolar. Teste presencial pendente.

## Pesquisa da Vara e retomada assistida
v0.11.4: log da v0.11.3 indicou TimeoutError após abrir Vara/Juízo, antes de confirmar digitação. Prioriza caminho mapeado da pesquisa e busca em painel, com leitura DOM em lote, foco explícito e digitação conferida. Se pesquisa não for localizada, oferece janela não modal para operador digitar 76834 no Edge e continuar o mesmo teste, sem recomeçar pelo juiz. Busca de opções em lote e correspondência exata mantidas. Não salva nem protocola. Causa específica do timeout ainda não comprovada; teste Windows/SISBAJUD pendente.

## Estabilização da digitação
v0.11.5: operador confirmou abertura da Vara/Juízo e digitação parcial de 834 em vez de 76834. Adicionada espera de estabilização de 1 segundo, pausa de 500 ms após limpeza e 350 ms entre dígitos, conferência de cada prefixo e do código completo após estabilização. Até três tentativas controladas de digitação, sem repetir o clique de seleção. Interrompe se foco, campo ou código não forem confirmados. A causa da perda dos primeiros dígitos ainda não foi comprovada. Demais etapas e modo assistido preservados; sem Aplicar, Salvar ou Protocolar. Teste presencial pendente.

## Validação presencial da v0.11.5
Validação presencial de 15/12/2026: operador confirmou duas execuções completas da v0.11.5, com magistrado, Vara/Juízo 76834, processo, natureza, exequente, CPF/CNPJ, clique Incluir e valor da CDA. Aplicar, conferência do executado/relacionamentos, salvar, certidões e protocolo não foram testados nesta versão. Esta é a base validada de preenchimento, não de operação judicial completa.

## Teste de classificação
v0.12.0 experimental: preservado preenchimento validado v0.11.5. Exige cadastro novo; aplica CDA após confirmação visual do botão adjacente e conferência do valor; trata avisos específicos do código original. Novo grade.py lê tabela/grade estruturada, localiza CPF/CNPJ exato, compara nome normalizado com SequenceMatcher (superior a 75%) e classifica 0/0 como SEM RELACIONAMENTO, demais indicadores válidos como COM RELACIONAMENTO; nome divergente quando <=75%. Dados ficam em memória; log apenas similaridade, contagens e classificação. Não salva, protocola, gera PDF ou escreve resultado definitivo em relatório. Grade sem estrutura reconhecida interrompe com motivo; validação presencial pendente.
Na lista de minutas, carregue a planilha, escolha a linha e clique Testar preenchimento e classificação (sem salvar). Confirme o botão Aplicar destacado.

## Encaminhamento das rotinas
v0.13.0 experimental: mantém diagnóstico da v0.12.0 e acrescenta modo Executar rotina (sem protocolar) para uma linha autorizada. Nome divergente: relatório local; 0/0: menu Ações da linha confirmada, certidão, conferência de tipo e CPF/CNPJ por pypdf e relatório; se PDF automático não for obtido, escolha manual do arquivo salvo, sem repetir geração. Com relacionamento: clique único em Salvar após autorização e conferência da classificação e processo; verifica detalhamento e encerra antes de protocolar. Não registra MINUTADO sem protocolo efetivo. Bloqueio de repetição na sessão e de PDF existente, sem proteção persistente contra minutas anteriores. Retorno à lista permanece manual. Não há execução em lote nesta versão. v0.12.0 ainda sem validação presencial informada; v0.13.0 também pendente. Preserve v0.11.5 como base de preenchimento validada.
Execute INSTALAR.bat novamente para instalar pypdf. Primeiro valide a classificação no modo de teste; só use o modo de encaminhamento em processo autorizado e sem operação anterior.

## Validação da classificação e correção do menu de certidão
v0.13.1: teste presencial da v0.13.0 confirmou preenchimento, Incluir, fechamento dos dois avisos conhecidos, aplicação da CDA, similaridade 96,63%, indicadores 0/0 e abertura do menu Ações. Geração interrompida antes do clique na opção de certidão. Corrigida identificação do item por texto completo ou abreviado, normalizando maiúsculas, acentos e espaços e verificando alvo único e habilitado. Geração e salvamento do PDF ainda não validados. Sem protocolo nesta versão.

## v0.14.0 — Lote completo
v0.14.0 experimental — 16/12/2026. Operador validou rotina Sem Relacionamento na v0.13.1. Lote sequencial desde linha escolhida, relatório único, senha de protocolo solicitada uma vez em campo protegido local, sem confirmações intermediárias de teste. Nome divergente e certidão seguem classificação; com relacionamento salva, verifica detalhamento, identifica diálogo protegido, confirma uma vez, verifica ordem e recibo PDF antes de registrar MINUTADO. Retorno automático por menu identificado; se não reconhecido, interrompe. Falhas de identificação ou captura PDF interrompem sem assistência modal. Sem garantia persistente contra repetição de protocolo após reinício; conferir operações anteriores antes de iniciar. Código novo não compilado nem testado em Windows/SISBAJUD. Usar apenas processos autorizados; testar primeiro em ambiente apropriado.

v0.14.1 — 16/12/2026: corrigida regressão de Incluir da v0.14.0. Restaurado seletor estrutural da v0.13.1, sem confirmação manual, com verificação do CPF/CNPJ adjacente, posição e habilitação do botão. Demais etapas inalteradas. Validação presencial pendente.

v0.14.2 — 16/12/2026: correção do fechamento da aba PDF após gravação, incluindo visualizador blob vinculado à aba original; restaura foco e amplia identificação do menu de retorno. Interface recupera tema original, cabeçalho, abas, tabela Excel, métricas e senha protegida; calibração de imagens substituída por mapeamento DOM. Validação Windows pendente; se aba ou menu não identificado, interrompe sem repetir operação.

v0.14.3 — 16/12/2026: fechamento PDF validado pelo operador na v0.14.2. Ampliada identificação do menu lateral por rótulos, classes de ícones e SVG de três linhas, com restrição à região superior esquerda e alvo único; opção Minuta reconhecida por texto normalizado. Logs de candidatos e cliques. Retorno ainda pendente de validação presencial.

v0.14.4 — 16/12/2026: retorno utiliza seletores específicos do menu lateral e link Minuta, com unicidade, visibilidade e habilitação. Sem alterações nas demais rotinas. Validação presencial pendente.

v0.14.5 — 16/12/2026: prioriza atalho Minutas pendentes por texto ou rótulo exato, visível e único; aguarda Nova. Menu lateral permanece alternativa quando atalho indisponível ou ambíguo. Sem alterações no preenchimento, PDF ou layout. Validação presencial pendente.

v0.14.6 — 16/12/2026: SEM RELACIONAMENTO validado pelo operador na v0.14.5. COM RELACIONAMENTO retorna diretamente ao endereço oficial /minuta na mesma sessão após conclusão; demais classificações preservam atalho Minutas pendentes e usam endereço direto se indisponível ou ambíguo. Confere domínio, rota e botão Nova antes de continuar. Retorno direto pendente de teste presencial.

v0.15.0 — 16/12/2026: retorno com relacionamento validado pelo operador na v0.14.6. Execução completa individual e sequencial, parada cooperativa entre linhas, interrupção em linha inválida ou duplicada, seleção acompanha execução e relatório por execução. Playwright síncrono permanece na thread principal; interface responde entre linhas, não durante chamadas bloqueantes. Nome divergente e novos controles pendentes de validação.
