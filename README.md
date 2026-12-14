# Minutar Sisbajud — Playwright — Beta 0.1.0

Primeira versão **avulsa**, baseada nas regras e na planilha do protótipo enviado. Não importa nem modifica o robô integrado. Não utiliza imagens, PyAutoGUI, coordenadas ou calibragem para interagir com o site.

Foi testada com Chromium e páginas locais que simulam o formulário, confirmação e downloads. **Ainda não foi validada no Sisbajud real.** Os rótulos e controles do formulário real podem exigir ajuste nesta primeira versão. Se um controle não for identificado de forma única, a linha recebe o motivo e não se presume que a etapa foi feita.

## Instalar e abrir

1. Extraia a pasta completa em uma pasta gravável do computador.
2. Tenha Python 3.12 ou superior com o Python Launcher e Edge ou Chrome instalado.
3. Execute **INSTALAR.bat**, uma única vez, com internet. Ele cria um ambiente `.venv` na própria pasta e instala Playwright, openpyxl e pypdf.
4. Execute **INICIAR.bat**.
5. Clique em **Abrir navegador**. Faça o login no Sisbajud nesse navegador. O robô reutiliza a sessão autenticada via conexão local, como as outras rotinas Playwright.
6. Deixe apenas uma aba de Ordens Judiciais ou de minuta aberta nesse navegador e clique em **Verificar conexão**.

Não é necessário instalar o navegador Chromium do Playwright para usar o Edge/Chrome já instalado.

## Planilha

Use **MODELO_MINUTAR.xlsx** incluído ou o botão **Modelo XLSX**. As seis colunas são:

| Coluna | Conteúdo |
|---|---|
| Magistrado | Nome do juiz solicitante conforme aparece no seletor do site |
| Número do processo | CNJ completo como texto, com ou sem pontuação |
| Nome do exequente | Nome a preencher no formulário |
| Nome do executado | Nome esperado para conferir o documento incluído |
| Documento do executado | CPF ou CNPJ completo; prefira texto para preservar zeros |
| Valor da CDA | Valor positivo, numérico ou no formato brasileiro, como 1.234,56 |

Os cabeçalhos podem estar em outra ordem. A versão preserva a validação dos documentos do protótipo: quantidade de dígitos e verificadores. Restaura zeros quando a máscara numérica do Excel informa expressamente a largura do CPF/CNPJ. Linhas inválidas são anotadas e puladas, sem impedir as seguintes. Não usa fórmulas do Excel como entrada.

Carregue a planilha. Duplo clique permite corrigir as seis colunas na interface; as correções não alteram o Excel original. A coluna Resultado informa a situação da linha.

## Primeiro teste

1. Confira **Vara/Juízo** e **Natureza**. Os padrões do protótipo são `76834` e `Execução fiscal`; podem ser alterados antes de começar.
2. Escolha a pasta dos PDFs e relatórios.
3. A senha já preenchida no diálogo do site será respeitada. Se o diálogo estiver vazio, será usada a senha preenchida na interface. A senha não é gravada em arquivo, relatório, mapa ou histórico.
4. Para validar esta primeira versão, selecione uma linha e clique em **Executar seleção**.
5. Depois da validação, **Iniciar lote** executa a lista carregada.

## Fluxo implementado

- Volta à lista e aciona Nova.
- Preenche tipo de ordem quando exposto, magistrado, vara, processo, natureza, exequente e CPF/CNPJ.
- Inclui o executado, confere seu documento e nome, preenche o valor, aplica e confere o valor na grade.
- Mantém a regra de conferência nominal do protótipo, com similaridade mínima de 75% quando o nome não coincidir diretamente.
- Aviso de situação cadastral não regular/ativa na Receita não impede continuar. Documento inválido ou inexistente gera resultado de erro da linha.
- Se os indicadores Relacionamentos e Atingidas forem 0/0, gera e baixa a certidão de impossibilidade, na pasta **Sem relacionamento**, com o número do processo como nome.
- Havendo relacionamento, salva a minuta e confere o processo no detalhamento. Clica em **Protocolar**, trata a confirmação com senha já preenchida ou informada na interface e aguarda situação de protocolo efetivado.
- Só considera protocolo confirmado quando encontra o número e a situação correspondente. Enviar a confirmação não equivale, por si só, a sucesso.
- Baixa o PDF do site e confere processo e protocolo no conteúdo. Salva como **NUMERO_DO_PROCESSO.pdf**. Certidões são conferidas pelo CPF integral ou raiz do CNPJ.

A primeira versão não possui uma rotina específica para vários executados agrupados em uma única ordem: cada linha representa a solicitação descrita. Um mesmo processo já registrado com dados diferentes fica para conferência, sem criar outra ordem silenciosamente.

## Histórico e recuperação

`historico_minutar.jsonl` registra os checkpoints essenciais antes de Salvar e Protocolar. `RESULTADO.xlsx` contém os resultados e a aba **Resumo da execução**, com horários, tempos total e líquido e médias.

- Se o protocolo já foi confirmado e apenas o PDF falhou, a retomada usa o endereço da ordem e tenta obter o PDF, **sem protocolar novamente**.
- Minuta salva com endereço específico confirmado pode ser retomada a partir dela, sem criar outra.
- Se um envio de Salvar ou Protocolar ficou sem confirmação, o resultado fica pendente de conferência. Não repete o envio automaticamente.
- PDF diferente já existente é preservado.
- O histórico acompanha a pasta escolhida. Preserve o mesmo histórico ao continuar o mesmo lote; apagar o histórico ou trocar de pasta elimina a proteção de continuidade daquela pasta.

A pausa é aplicada entre linhas. **Parar** solicita interrupção nos pontos de conferência; um comando que já foi enviado ao site pode terminar antes da parada. **Continuar** preserva a seleção original e os tempos acumulados. Erros de linha e documentos não aptos são anotados; as próximas linhas continuam. Problemas de conexão/preparação podem interromper a execução sem apagar o histórico.

## Quando não encontrar um campo

Deixe a tela que gerou o problema aberta e clique em **Mapear página**. O arquivo `mapa_campos.json` registra nomes, tipos e identificadores dos controles, sem valores dos inputs ou campos de senha. O último erro também tenta salvar um mapa estrutural local. Envie o log e esse mapa para ajustar os seletores da próxima Beta. Não há captura nem upload automático de páginas ou dados.

## Compatibilidade futura

O serviço avulso usa conexão local CDP, eventos, cancelamento cooperativo, registros por linha, histórico durável e exportação XLSX. Essas partes foram separadas da interface para facilitar a integração posterior. A versão principal permanece inalterada.

## Testes

`tests/test_fluxo_playwright.py`: Chromium real com servidor local simulado, incluindo conexão CDP a um Chromium já aberto, senha preenchida no site, senha da interface, certidão sem relacionamento, download real, PDF pendente recuperado sem repetir protocolo, PDF de outro processo recusado, CNPJ raiz e histórico de envio incerto.

`tests/test_lote_e_historico.py`: lote segue após erro/não apto, relatório XLSX, métricas, pausa/continuação, senha removida das mensagens, chave estável e persistência do histórico.

Para executar os testes de desenvolvimento, instale `requirements-test.txt`; ajuste o executável do Chromium no teste conforme a máquina. O teste de navegação não acessa o Sisbajud real.
