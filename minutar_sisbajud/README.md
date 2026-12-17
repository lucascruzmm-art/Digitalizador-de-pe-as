# Minutar ordem — integração 1.4.0

Motor de preenchimento e rotinas adaptados do ROB-STJ2 0.15.0 recebido pelo usuário. Os sete arquivos recebidos estão preservados em `original/` como referência; execute o `iniciar.bat` da pasta principal para usar a integração.

## Uso

1. Marque **Minutar ordem**. Execute esta função separadamente de SAJ, relacionamento e desdobramento.
2. Use **Modelo de planilha** ou carregue seu XLSX de seis colunas na ordem: **Magistrado**, **Número do processo**, **Nome do exequente**, **Nome do executado**, **Documento do executado**, **Valor da CDA**. Processo e documento devem ser texto. O modelo já formata essas duas colunas como texto.
3. Escolha **Pasta de minutas e recibos** e clique em **Conferir planilha e ações**. Dois cliques/F2 permitem editar os seis campos na sessão, sem modificar o Excel original.
4. Use **Abrir navegador**, faça login manualmente e deixe **Minutas Pendentes** aberta. Clique **Verificar conexão** e escolha a aba. A rotina usa o navegador local do integrado, com Playwright na thread de execução.
5. Se o site não preencher a senha automaticamente, informe **Senha para protocolar** na interface. A senha fica somente em memória, é mantida durante a pausa e limpa ao terminar, parar ou sair deste modo. Não vai para preferências, histórico ou relatório.
6. Clique em **Iniciar lote** ou selecione linhas e use **Executar seleção**. **Pausar/Continuar** e o canto superior esquerdo do mouse suspendem e retomam a execução a partir do processo atual. Uma chamada do navegador já enviada pode terminar antes de a pausa ser observada.

O preenchimento preserva a Vara/Juízo **76834** e a natureza **Execução fiscal** do motor recebido. Pesquisa o magistrado pelo nome, preenche processo, exequente, documento e CDA, aplica o valor e confere a linha do executado antes de agir. Documento inválido, linha incompleta ou duplicidade são anotados; segue para os próximos processos elegíveis.

## Resultados

- **MINUTADO**: a ordem e o recibo PDF foram conferidos. O recibo fica em `Com relacionamento/NUMERO_DO_PROCESSO.pdf`.
- **SEM RELACIONAMENTO**: certidão PDF validada e salva em `Sem relacionamento/NUMERO_DO_PROCESSO.pdf`.
- **NOME DIVERGENTE**: registra a divergência conforme o critério de similaridade do motor recebido; não cria ordem.
- **Pendente**: informa a falha ou necessidade de conferência. Não transforma ausência de confirmação em sucesso.

O relatório é `RESULTADO_MINUTAR.xlsx`, com as seis colunas de entrada, resultado, PDF e data/hora. A entrada é preservada. Usa checkpoints a cada vinte alterações ou sessenta segundos, e força atualização ao finalizar/pausar; a interface recebe as linhas individualmente. Se o Excel estiver ocupado, preserva os resultados confirmados no diário e avisa sobre o relatório pendente.

## Retomada

`HISTORICO_MINUTAR.jsonl` registra cada etapa confirmada, em gravação incremental durável. `.MINUTAR_EM_EXECUCAO.lock` impede duas instâncias de trabalharem simultaneamente na mesma pasta. A trava é liberada pelo sistema operacional quando a execução termina ou cai.

Processos concluídos não são protocolados novamente. Recibo pendente ou removido retoma somente a geração do PDF quando há ordem confirmada e endereço registrado. Se Salvar/Confirmar foram enviados sem confirmação, tenta reconhecer por leitura a tela correta; sem evidência suficiente, registra **Pendente de conferência** e não envia outro protocolo. As informações e a assinatura dos dados precisam corresponder ao histórico. PDFs existentes não são sobrescritos.

O critério de identificação e validação de PDF do motor recebido foi preservado: tipo de documento, CPF/CNPJ e, para recibo, processo. A retomada exige também o registro correspondente, sem presumir conclusão a partir de um PDF antigo sem histórico integrado.

## Validação desta integração

Sessenta e dois scripts de regressão passaram, incluindo quinze testes de lote/persistência/navegação do Minutar e quatro testes de Chromium local com páginas fictícias. As seis verificações da interface passaram, incluindo alternância entre modos, senha, pausa/retomada e três tamanhos de janela. O monitor do mouse foi verificado também no novo modo.

Ainda requer validação no Sisbajud real. Os testes de DOM usam uma página equivalente e adaptam somente os caminhos estruturais da fixture; não substituem a conferência dos seletores no cartório. Não foram realizados protocolos reais nesta validação.
