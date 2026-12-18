# Auditoria de padronização das rotinas SAJ — 1.4.26

Base: commit [`11e10cfe68b7`](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29).

Escopo: seis funções SAJ do integrado. Foram conferidos os hashes de 12 arquivos e os métodos efetivamente usados por herança, mixins e wrappers; quatro sondas isoladas complementam a inspeção. Não houve acesso ao SAJ real nem alteração das rotinas. A 1.4.24 possui aprovação explícita do usuário; a 1.4.26 é a versão publicada examinada.

Há uma camada comum para parte dos atalhos, pausa e continuidade. A maior necessidade de padronização está no contexto antes da ação e na comprovação do resultado depois dela. Não é necessário reescrever todos os robôs.

Foram registrados 12 achados: seis de prioridade alta, cinco média e um baixa. A classificação representa prioridade de engenharia; não significa que todos os riscos ocorreram no uso real.

O XLSX contém matriz por rotina, achados, referências fixadas neste commit, sondas, contratos propostos, exceções e plano de migração. As colunas “Decisão do usuário” e “Observação do usuário” ficaram disponíveis para revisão.

## Achados

### A01 · Alta · Alt+L: confirmar a intenção e a janela

Limpar Autos exige tela de autos confirmada e ausência de diálogo. Liberar peças envia Alt+L no ramo alternativo após o clique mesmo quando o leitor não identificou formulário; a checagem geral do supervisor continua existindo.

A mesma tecla pode atuar em contextos diferentes; não há a mesma exigência local de formulário de destino antes de cada envio.

**Padrão recomendado:** Separar limpar_processo e liberar_documentos. Registrar atalhos por contexto; antes de liberar, exigir o formulário esperado ou aguardar sua abertura. Nunca inferir a intenção apenas da tecla.

**Evidência:** Inspeção + V03: sonda isolada registra Alt+L com leitor retornando None; não reproduz falha real do supervisor.

Fontes: [robosisbajud_integrado_5func_v1.PY:1554 — MotorIntegrado.liberar_pecas](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1554); [recuperacao_saj.py:20 — limpar_autos](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/recuperacao_saj.py#L20); [robosisbajud_integrado_5func_v1.PY:3424 — MotorIntegrado.clicar_quando_disponivel](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L3424).

### A02 · Alta · Salvar: mesma confirmação após clique e atalho

Na Digitalização, a espera de Salvar desabilitado é executada somente quando via=atalho. Clique retorna após a pausa. Petições têm protocolo/estado e reconferência; Observação confere texto antes de salvar, com encerramento posterior do editor.

Mesmo comando tem níveis diferentes de comprovação conforme a via ou a rotina. Enviar um comando não deve, por si só, significar gravação concluída.

**Padrão recomendado:** Usar o mesmo verificador pós-Salvar para clique e Alt+S, com prova específica de cada tela. Preservar gravação incerta e impedir repetição automática quando não se conhece o resultado.

**Evidência:** Inspeção + V01: com Salvar ainda habilitado no cenário simulado, clique retorna; atalho mantém estado incerto e falha após seu limite.

Fontes: [robosisbajud_integrado_5func_v1.PY:1107 — MotorIntegrado.clicar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1107); [robosisbajud_integrado_5func_v1.PY:695 — PeticoesIntegradas.salvar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L695); [peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py:943 — Motor.salvar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py#L943); [editor_observacao.py:223 — EditorConferido.processar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/editor_observacao.py#L223).

### A03 · Alta · Fechar: confirmação real do encerramento

Autos e petições verificam HWND/visibilidade do formulário. Digitalização aguarda a imagem do título sumir; Observação e Pendências também possuem encerramentos verificados por imagem. Recuperação possui outra implementação com Alt+F e WM_CLOSE.

Não encontrar uma imagem pode significar recorte/obstrução, sem provar que a janela fechou. A etapa seguinte pode tentar operar por trás do cadastro.

**Padrão recomendado:** Uma operação fechar_formulario comum deve comprovar encerramento do alvo nativo quando identificado; imagem sozinha deve permanecer inconclusiva se houver evidência de janela aberta. Não fechar a moldura principal.

**Evidência:** Inspeção + V02: título deixa de ser encontrado no cenário isolado e Digitalização muda para principal sem exigir uma prova nativa de fechamento.

Fontes: [robosisbajud_integrado_5func_v1.PY:1237 — MotorIntegrado.fechar_digitalizacao](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1237); [robosisbajud_integrado_5func_v1.PY:1253 — MotorIntegrado.fechar_autos_para_observacao](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1253); [peticoes_sigilosas/cadastro_adaptativo.py:180 — CadastroAdaptativo.confirmar_fechamento_cadastro](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L180); [editor_observacao.py:223 — EditorConferido.processar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/editor_observacao.py#L223); [robo_transicao_fila_v1.py:1556 — Motor.fechar_pendencias](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_transicao_fila_v1.py#L1556); [recuperacao_saj.py:36 — fechar_pagina](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/recuperacao_saj.py#L36).

### A04 · Alta · Janela cortada: reconhecimento e botões acessíveis

Petições dispõem de localização estrutural, área útil do monitor, estado lógico do botão e alternativa para título cortado. Digitalização e Observação já têm atalhos, mas parte do caminho depende primeiro da imagem do título.

O tratamento robusto de rodapé/título cortado ainda é específico de petições; a existência de Alt+S/Alt+F não elimina dependências anteriores à tentativa do atalho.

**Padrão recomendado:** Generalizar a descoberta do formulário, a distinção habilitado/acessível e o tratamento da área útil, com adaptadores de cada tela. Preservar os atalhos já autorizados.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [peticoes_sigilosas/cadastro_adaptativo.py:29 — formulario](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L29); [peticoes_sigilosas/cadastro_adaptativo.py:74 — acessivel](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L74); [peticoes_sigilosas/cadastro_adaptativo.py:81 — botao](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L81); [peticoes_sigilosas/cadastro_adaptativo.py:94 — CadastroAdaptativo.localizar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L94); [robosisbajud_integrado_5func_v1.PY:245 — ObservadorIntegrado.clicar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L245); [robosisbajud_integrado_5func_v1.PY:1237 — MotorIntegrado.fechar_digitalizacao](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1237).

### A05 · Alta · Clicar: validação do destino e classificação do envio

Salvar/Fechar e parte das limpezas usam atalhos_saj.acionar, que valida contexto e distingue envio incerto. Cliques gerais herdados do motor principal fazem localizar → verificar → pg.click. Pendências têm janela_saj_no_ponto.

As garantias de alvo e de incerteza não são uniformes entre movimentos físicos equivalentes.

**Padrão recomendado:** Encaminhar todos os cliques para um executor comum com HWND/PID/alvo/hit-test, estado habilitado e resultado de envio. Atalho só quando conhecido e autorizado para aquela ação; não inventar atalhos de Importar ou Remover sigilo.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [atalhos_saj.py:68 — acionar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/atalhos_saj.py#L68); [robo_sisbajud_v9.py:1443 — Motor.clicar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_sisbajud_v9.py#L1443); [robo_transicao_fila_v1.py:929 — Motor.clicar_caixa](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_transicao_fila_v1.py#L929); [robosisbajud_integrado_5func_v1.PY:1107 — MotorIntegrado.clicar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1107).

### A06 · Alta · Conclusão: disponibilidade de tela × resultado da ação

Petições reconferem protocolo e sigilo após salvar. Decisão verifica encerramento do menu e disponibilidade dos autos. Liberação verifica formulário encerrado e autos disponíveis duas vezes. Observação valida conteúdo antes de salvar; transição valida seleção e desaparecimento da janela.

A tela estar disponível não é sempre a mesma prova de que o dado ou documento foi alterado. Os critérios devem ser explícitos e próprios de cada operação.

**Padrão recomendado:** Definir confirmar_resultado por ação: estado final do documento/caixa/texto/pendência quando disponível. Se só houver evidência de envio ou de janela encerrada, registrar esse nível sem equipará-lo automaticamente a uma leitura do resultado persistido.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [robosisbajud_integrado_5func_v1.PY:695 — PeticoesIntegradas.salvar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L695); [robosisbajud_integrado_5func_v1.PY:1631 — MotorIntegrado.tratar_sigilo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1631); [robosisbajud_integrado_5func_v1.PY:1606 — MotorIntegrado.aguardar_gravacao_liberacao](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1606); [editor_observacao.py:223 — EditorConferido.processar](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/editor_observacao.py#L223); [robo_transicao_fila_v1.py:1589 — Motor.tratar_pendencias](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_transicao_fila_v1.py#L1589).

### A07 · Média · Limpar sem efeito: alternativa e tempo

Autos conferem em até 2 s após clique e tentam Alt+L uma vez, com mais até 5 s. Digitalização usa a camada comum para envio; se o clique ocorreu mas o campo permanece preenchido, a base aguarda 6 s e volta a tentar, dentro do orçamento externo.

A alternativa após clique sem efeito é diferente, embora o objetivo seja preparar o próximo número.

**Padrão recomendado:** Padronizar o ciclo idempotente: ler campo → acionar → confirmar vazio; se comprovadamente não aplicado, tentar a alternativa uma vez no mesmo contexto. Não usar essa política para Salvar/Assinar com resultado incerto.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [robosisbajud_integrado_5func_v1.PY:3361 — MotorIntegrado.limpar_para_proximo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L3361); [robosisbajud_integrado_5func_v1.PY:3424 — MotorIntegrado.clicar_quando_disponivel](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L3424); [robo_sisbajud_v9.py:1646 — Motor.limpar_para_proximo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_sisbajud_v9.py#L1646).

### A08 · Média · Preencher processo: achar a caixa correta

Autos procuram a primeira caixa EDIT abaixo do rótulo, com contexto e hit-test. Digitalização ainda herda a posição abaixo do rótulo por imagem. O Fluxo usa painel/campo próprios e digita a parte aceita naquela pesquisa.

O mecanismo de localizar/focar/validar o campo é desigual; a máscara e o conteúdo enviados realmente variam por tela.

**Padrão recomendado:** Compartilhar o contrato de campo: localizar por controle/semântica, validar foco e destino, preservar foro e Outros nº. Manter adaptadores de máscara e os dados próprios da consulta, sem forçar o mesmo preenchimento em todas.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [robosisbajud_integrado_5func_v1.PY:2066 — MotorIntegrado.localizar_campo_processo_autos](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L2066); [robosisbajud_integrado_5func_v1.PY:2094 — MotorIntegrado.clicar_campo_processo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L2094); [robo_sisbajud_v9.py:1421 — Motor.clicar_campo_processo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_sisbajud_v9.py#L1421); [consulta_saj.py:553 — ConsultaConferida.consultar_processo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/consulta_saj.py#L553).

### A09 · Média · Caixinha: ler, agir uma vez e reler

Sigilo externo ganhou BM_GETCHECK e alternativas visuais; Observação usa contraste/borda e Espaço; Pendências usam análise visual das caixas e verificam que outras não ficaram marcadas. A seleção da liberação tem outro detector.

Há funções semelhantes com formatos diferentes de estado; desconhecido/desabilitado/ausente não devem ser confundidos.

**Padrão recomendado:** Criar estado comum MARCADO/DESMARCADO/DESABILITADO/NÃO_IDENTIFICADO. Agir apenas se o estado inicial exigir mudança; reler depois. Manter a regra de seleção específica de cada função.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [peticoes_sigilosas/cadastro_adaptativo.py:131 — CadastroAdaptativo.estado_sigilo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L131); [consulta_saj.py:343 — ConsultaConferida.selecionar_e_conferir_processo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/consulta_saj.py#L343); [robo_transicao_fila_v1.py:1485 — Motor.estado_caixa](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_transicao_fila_v1.py#L1485); [robo_transicao_fila_v1.py:1530 — Motor.conferir_outras_marcadas](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robo_transicao_fila_v1.py#L1530); [robosisbajud_integrado_5func_v1.PY:1529 — MotorIntegrado.selecionar_todas](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L1529).

### A10 · Média · Esperas, chamadas nativas e pausa

Há pausas fixas aprovadas, limites condicionais e orçamentos do supervisor. Mensagens de petições têm limite de 250 ms; escrita direta do editor usa 1 s. Comandos MDI usam SendMessage sem timeout local. Existem chamadas internas sequenciais dentro de limites externos.

Um limite externo não garante duração máxima real se uma chamada interna bloqueia. A pausa imediata depende também dessas chamadas retornarem.

**Padrão recomendado:** Centralizar perfis por ação, mantendo os valores aprovados; usar prazo absoluto e repassar o tempo restante às chamadas internas. Conservar verificação de pausa entre passos e usar chamadas nativas com timeout onde possível.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [peticoes_sigilosas/cadastro_adaptativo.py:7 — mensagem](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/cadastro_adaptativo.py#L7); [editor_observacao.py:120 — LeitorEditorWindows.escrever_diretamente](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/editor_observacao.py#L120); [atalhos_saj.py:10 — conferir](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/atalhos_saj.py#L10); [robosisbajud_integrado_5func_v1.PY:3311 — MotorIntegrado.recuperar_apos_erro](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L3311); [controle_execucao.py:42 — SinalExecucao.pedir_pausa](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/controle_execucao.py#L42).

### A11 · Média · Recuperar foco: política uniforme

O Fluxo só devolve foco automaticamente quando a janela ativa é do próprio robô. reativar_saj pode pedir primeiro plano para o SAJ conhecido em recuperação. O cadastro e o editor possuem validações próprias de foco.

A experiência muda conforme a etapa: em um caminho espera; em outro tenta trazer o SAJ para frente.

**Padrão recomendado:** Uma política comum deve distinguir próprio robô, janela reconhecida do mesmo SAJ, modal bloqueante e outro aplicativo. Reativar apenas nos casos permitidos; em outro aplicativo, aguardar/pausar sem enviar comandos.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [consulta_saj.py:286 — ConsultaConferida.retornar_foco_do_robo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/consulta_saj.py#L286); [consulta_saj.py:308 — ConsultaConferida.verificar_foco_consulta](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/consulta_saj.py#L308); [recuperacao_saj.py:117 — reativar_saj](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/recuperacao_saj.py#L117); [peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py:266 — Motor.contexto](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py#L266); [editor_observacao.py:147 — EditorConferido.focar_campo_observacao](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/editor_observacao.py#L147).

### A12 · Baixa · Organização, estados e diagnóstico

O integrado combina herança, mixins, sobrescritas, wrappers por instância e substituição AST de Ctrl+A. Há estados tipados para parte dos envios e RuntimeError/textos em outros caminhos; normalização de rótulos existe em vários módulos.

Correção aplicada em um caminho pode não alcançar outro equivalente. Uma auditoria apenas por nome de arquivo ou grep pode apontar o método errado.

**Padrão recomendado:** Extrair serviços comuns gradualmente, por adaptadores, sem reescrever os motores aprovados. Unificar códigos de ocorrência e normalização de rótulos, preservando textos de usuário e identidade de documentos.

**Evidência:** Inspeção do caminho efetivo; risco potencial, não incidente comprovado no SAJ real.

Fontes: [robosisbajud_integrado_5func_v1.PY:101 — carregar_modulo](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L101); [robosisbajud_integrado_5func_v1.PY:36 — RetirarAtalhoCtrlA](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L36); [robosisbajud_integrado_5func_v1.PY:918 — MotorIntegrado._instalar_atalho_fechar_pendencias](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L918); [robosisbajud_integrado_5func_v1.PY:939 — MotorIntegrado._instalar_observacao_continuidade](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/robosisbajud_integrado_5func_v1.PY#L939); [saj_continuidade.py:224 — Supervisor](https://github.com/lucascruzmm-art/Robo-Sisbajud/blob/11e10cfe68b72df6411c8881b41d950a700c9f29/saj_continuidade.py#L224).

## Diferenças de negócio que devem permanecer

- **Caixinha do resultado:** Obrigatória para Observação; não é requisito da abertura por F12. Não reintroduzir essa dependência.
- **Número do processo:** Não voltar a exigir leitura numérica após F12. A conferência de identidade no Cadastro de petições e no preenchimento de campos é uma etapa distinta.
- **Alt+L / Alt+C:** Alt+L limpa em uma tela e libera em outra; Alt+C consulta no Fluxo e confirma em Pendências. Não podem ser chaves globais sem contexto.
- **Limpar observação:** É uma ação sobre o texto, com confirmação. Não compartilhar o comando de limpeza do campo Processo.
- **Gravação:** Salvar existe na juntada, petições e Observação. Decisão, liberação e transição têm seus próprios comandos de aplicação.
- **Fechamento entre funções:** Digitalização fecha quando vai para outra rotina; Autos fecham antes de Observação. Sem essa troca, preservar Limpar para o próximo processo.
- **Repetição:** Consultas podem ser repetidas. Uma gravação/assinatura de resultado incerto não deve ser reenviada automaticamente.
- **Dados e rótulos:** Normalizar rótulos do programa não autoriza mudar o texto da observação, os documentos ou os números fornecidos pelo usuário.

## Proposta de implantação

1. **Definir contratos e proteger contextos (A01–A06).** Criar adaptadores por tela; começar com Alt+L por intenção, confirmação de Fechar e pós-condição única para Salvar. Validar: Botões fora da tela, título cortado, modal bloqueante, comando sem efeito e gravação incerta.
2. **Unificar limpeza e campos (A07–A08).** Mesma política de campo correto, foco, tentativa alternativa e vazio confirmado; preservar máscaras e regras de cada tela. Validar: Duas ou mais linhas, com/sem peças, preservando foro e ações anteriores.
3. **Unificar leitura de estado, prazos e foco (A09–A11).** Estados comuns das caixas, política de retorno de foco e prazos absolutos em chamadas internas. Validar: Pausa durante leitura/espera, máquina virtual lenta, outro aplicativo ativo e retorno da assinatura.
4. **Consolidar diagnóstico e retirar duplicações gradualmente (A12).** Migrar rotinas uma a uma, com logs equivalentes e testes das combinações aprovadas. Validar: Comparar resultados e movimentos antes/depois; aprovar em uso real antes de migrar a próxima parte.

A migração deve começar pelos comandos de janela e pelas confirmações de gravação, com adaptadores e testes das combinações já utilizadas. Nenhuma mudança de prazo, seleção, fluxo ou forma de salvar foi aplicada por esta auditoria.
