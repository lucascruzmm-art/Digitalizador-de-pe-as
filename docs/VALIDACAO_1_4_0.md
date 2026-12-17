# Integração Minutar — versão 1.4.0

## Minutar ordem integrado — 1.4.0

Minutar ordem passa a executar o motor Playwright finalizado enviado pelo usuário, origem ROB-STJ2 0.15.0. Reutiliza os seletores e a sequência de preenchimento, classificação, certidão, salvamento, protocolo e recibo. A interface principal recebe a tabela de seis colunas, modelo XLSX, edição na sessão, navegador compartilhado, senha protegida em memória e execução em thread própria, com pausa/retomada e canto do mouse. Mantém a Vara/Juízo 76834 e natureza Execução fiscal do motor recebido.

Selecione Minutar ordem, carregue a planilha, escolha a pasta, confira e selecione a aba de Minutas Pendentes pelo botão Verificar conexão. Use Iniciar lote ou Executar seleção. Senha no aplicativo é opcional quando o próprio site a preenche. Consulte [o guia de Minutar](minutar_sisbajud/README.md) para colunas, resultados e retomada.

Grava RESULTADO_MINUTAR.xlsx, PDFs em Com relacionamento/Sem relacionamento e diário incremental HISTORICO_MINUTAR.jsonl. Mantém sucesso confirmado mesmo se o retorno à lista falhar. Recibo pendente pode ser recuperado sem reenviar protocolo; comando sem confirmação suficiente fica para conferência. Não sobrescreve PDFs nem assume conclusão a partir de documento antigo sem histórico correspondente. A pasta possui trava para impedir execuções simultâneas.

Passaram 62 scripts de regressão, incluindo 19 testes do Minutar, e seis scripts de interface. O fluxo em Chromium usa páginas fictícias; a nova integração aguarda validação no cartório. Bases aprovadas, históricos das demais funções, três relatórios do relacionamento, Proporção, vinte tentativas e pausa pelo mouse preservados.

## Origem e adaptação

ZIP recebido: ROB-STJ2-1abe058cd3bd07d80b38a6c4e87a1991e95b86f9.zip, SHA-256 05b47577d86a1e5b1cc83627b4d10fd8d2ff3b9bdd267ab526a1265688d81d64. O app se identifica como 0.15.0. README e comentários antigos do ZIP descrevem fases experimentais anteriores; a sequência final está no app/rotinas e no fim do histórico. Arquivos recebidos preservados byte a byte em minutar_sisbajud/original com hashes em ORIGEM.json.

As funções de pesquisa do magistrado e preenchimento foram extraídas para Preenchimento. Preserva textos, caminhos estruturais, conferências e esperas do motor recebido, acrescentando verificações cooperativas de pausa e importações relativas. As funções posteriores reutilizam rotinas.py, com contexto de pasta/diário, registro antes dos cliques de gravação e suporte à senha que já está preenchida no site. Nenhuma reprodução por imagem ou coordenadas de tela foi introduzida.

A interface foi adaptada para os controles e navegador do integrado. Playwright trabalha somente na sua própria thread; o Tk consome a fila de eventos. A seleção da aba mantém o mesmo TargetID quando a página muda de minuta para ordem, permitindo retomar recibos. O diário verifica dados e sequência; não armazena senha nem parâmetros de URL. O registro é incremental e os relatórios são atualizados em checkpoints, evitando regravar toda a planilha por processo.

## Testes

- 62 scripts da regressão principal, todos aprovados.
- 15 testes do lote: classificação/arquivos, entrada, retomada, senha, PDF inválido, dados divergentes, protocolo não confirmado, retomada de recibo sem protocolo, recibo removido, trava, Excel ocupado, último evento incompleto, navegação e falha após resultado confirmado.
- Quatro cenários em Chromium local: com relacionamento/protocolo/recibo, senha preenchida pelo site, sem relacionamento/certidão e nome divergente. Requisições interceptadas; não acessam o serviço real. A fixture traduz os caminhos estruturais para elementos equivalentes do HTML de teste, preservando os seletores de produção.
- Seis scripts Tk: Minutar, pausa global, relacionamento visual, relacionamento integrado, pausa/proporção e desdobramento integrado. Troca entre os quatro modos, edição/entrada, worker, credencial, retomada e tamanhos 1366x850, 1100x720 e 1000x680.
- O teste visual antigo do relacionamento passou a aplicar explicitamente o renderizador de adaptação após mudar a geometria, eliminando dependência do tempo do callback. A árvore de Minutar também recebe o estilo compacto.

Não executa protocolo real nos testes. O sinal de pausa é imediato, mas uma chamada já enviada ao navegador pode concluir antes de retornar. Retomadas de ações incertas mantêm a conferência e não reenviam ordens às cegas. Validação no Sisbajud real ainda pendente.
