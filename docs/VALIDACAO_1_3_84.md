# Versão 1.3.84

A 1.3.83 foi aprovada pelo usuário e passa a ser referência estável. A atualização altera apenas os relatórios do relacionamento e a remoção do botão Modelo.

RESULTADO_GERAL.xlsx, SEM_RELACIONAMENTO.xlsx e Processos_pendentes.xlsx substituem os relatórios CSV gerados na pasta de execução. RESULTADO.xlsx e ENTRADA_CONSULTADA.xlsx são mantidos. O escritor Excel é atômico, preserva valores como texto/zeros à esquerda, formata os cabeçalhos em azul, congela a primeira linha e não interpreta conteúdo recebido como fórmula. O registro individual durável e os checkpoints mantêm a proteção contra perda de resultados quando o Excel está ocupado.

A retomada aceita relatórios XLSX e históricos CSV anteriores. O integrado passa a apontar o novo histórico; o seletor do avulso aceita Excel/CSV/registro individual. Não altera os arquivos antigos. CSV temporários internos para adaptação ao motor recebido não são relatórios publicados na pasta de execução. As antigas chaves de retorno com sufixo csv são mantidas como aliases internos dos novos caminhos XLSX para compatibilidade; há chaves novas xlsx.

Remove Modelo Excel tanto da interface integrada quanto dos atalhos do layout compacto e do avulso. Não remove Modelo de outras funções.

Testes verificam os cinco relatórios XLSX sem CSV na pasta, zeros à esquerda, texto semelhante a fórmula, retomada de XLSX isolado e CSV antigo sem consultas duplicadas. Passaram 17 testes de persistência e 10 ensaios de fluxo em Chromium local com requisições interceptadas. Interfaces integrada e avulsa foram exercitadas no Windows emulado em três tamanhos. A bateria de relacionamento cobre também documentos inexistentes, avisos e retentativas. Sem operação em SAJ/Sisbajud real; aparência e relatórios desta revisão aguardam validação do usuário.

Motores SAJ, financeiro, regras de consulta, PDFs e históricos preservados.
