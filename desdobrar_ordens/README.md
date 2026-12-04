# Desdobrar ordens — versão 0.1.1 (teste separado)

Programa independente dentro da pasta do robô integrado. Não importa, executa ou modifica o motor aprovado 1.3.29. Ainda aguarda teste do usuário no Sisbajud.

## Como abrir

1. Baixe o repositório completo e extraia o ZIP. Entre em `desdobrar_ordens`.
2. Com Python instalado no Windows, execute `instalar_bibliotecas.bat` uma vez.
3. Execute `iniciar_desdobrar.bat`.
4. Abra o Sisbajud no Edge, Chrome ou Firefox, já autenticado e maximizado. Use a mesma resolução, zoom e posição de rolagem da calibração.
5. Carregue o Excel `.xlsx`, com uma única coluna de números completos dos processos **armazenados como texto**. Cabeçalho `Processo` é opcional. Números gravados como células numéricas são recusados porque o Excel pode perder dígitos.
6. Calibre as referências abaixo. Depois de calibrar, volte à página inicial do Sisbajud com o menu fechado.
7. Para a primeira validação, selecione um processo e use **Executar selecionados**. O programa dá cinco segundos para colocar o navegador em primeiro plano. Use **Iniciar lote** depois de validar os passos.

## O que esta primeira versão faz

- Menu de três listras → Ordem judicial → Busca por filtros de pesquisa → Número do Processo → Consultar.
- Confirma o mesmo número na tabela de resultados e a situação `Respondida`.
- Folhinha vermelha: três pontinhos → Detalhar → confirma novamente o processo → lê o valor bloqueado total e a dívida da tabela verde.
- Menor que R$ 150,00: **IRRISÓRIO**. A partir de R$ 150,00 e menor que a dívida: **PARCIAL**. Igual à dívida: **INTEGRAL**. Maior: **INTEGRAL COM EXCESSO**. Comparação com `Decimal`, sem aproximação de ponto flutuante.
- Exportar PDF → aguarda a aba nova → Ctrl+S → mantém a pasta atual → nome completo do processo com `.pdf` → Salvar.
- Confirma a existência do arquivo, tamanho estável e cabeçalho `%PDF-`. Fecha somente a aba do PDF confirmada e retorna à ordem antes de continuar.
- Folhinha cinza: **BLOQUEIO NEGATIVO**, concluído sem abrir detalhamento ou exportar PDF nesta primeira etapa. O fluxo de PDF para negativos ainda não foi ensinado.
- Atualiza a interface e salva `resultados/ultimo_lote.xlsx` após cada conclusão ou erro. **Exportar Excel** permite escolher outro arquivo, sem alterar a planilha de entrada. Os registros técnicos ficam em `historicos/`.
- As colunas Processo, Status e Código vêm primeiro na exportação, seguidas dos valores, resultado e caminho do PDF. **Código fica vazio**: a correspondência ainda não foi definida pelo usuário. A integração com juntada/observação será feita posteriormente.

A sequência desta versão termina no PDF salvo. Não salva alterações em ordens, não desbloqueia, não transfere valores nem envia ordens judiciais.

## Calibração

São **10 imagens** e **4 regiões de leitura**, capturadas no seu próprio computador. As imagens inline do chat não foram recriadas como se fossem os recortes originais. Abra a tela correspondente manualmente, escolha a referência na lista e clique em **Capturar referência escolhida**. A interface desaparece e a tela congela: arraste o retângulo desejado e solte. Esc cancela. Reabra a interface quando precisar trocar de referência; não há avanço automático.

Imagens:

1. `menu`: somente o botão de três listras com menu fechado.
2. `ordem`: opção Ordem judicial no menu aberto.
3. `filtros`: aba Busca por filtros de pesquisa.
4. `processo`: faixa do rótulo Número do Processo **dentro do campo**, sem incluir um número variável. O centro do recorte precisa dar foco ao input ao clicar.
5. `consultar`: botão azul Consultar da página Ordens Judiciais.
6. `vermelha`: somente a folhinha vermelha da linha da ordem; não incluir o envelope.
7. `cinza`: somente a folhinha cinza da linha da ordem. Pode ser calibrada quando houver um exemplo, mas um caso cinza sem referência será interrompido para conferência.
8. `acoes`: os três pontinhos da coluna Ações.
9. `detalhar`: opção Detalhar no menu aberto.
10. `exportar`: botão Exportar PDF do detalhamento.

Regiões:

- `resultados`: tabela inteira, incluindo todas as linhas visíveis, números dos processos, situação, folhinhas e coluna Ações. **Não incluir o campo de pesquisa acima**, pois o número apareceria duas vezes.
- `cnj_detalhe`: número completo do processo no cabeçalho do detalhamento.
- `bloqueado`: rótulo “Valor bloqueado (bloqueio original e reiterações)” e seu valor total. Não incluir valores de outras tabelas.
- `divida`: somente o valor da dívida da coluna Valor na primeira tabela verde, sem o Saldo Bloqueado Remanescente, que pode repetir o número. Inclua espaço para valores mais longos.

O OCR é local, pelo Windows, com os idiomas de reconhecimento instalados. Não envia capturas para serviços externos. Os valores são lidos duas vezes e precisam coincidir. A resolução é verificada antes da execução. As posições das quatro regiões são fixas nesta beta: mudanças no layout, zoom ou rolagem exigem recalibrar. As imagens ficam em `imagens/` e as posições em `calibracao.json`, apenas nesta subpasta.

## Limites de teste

- Nesta beta, use consultas que retornem **uma única ordem, para um único executado**, com uma página de resultados e valores visíveis como nas telas ensinadas. Várias ordens visíveis são recusadas; páginas adicionais e vários executados ainda não têm regra de seleção/agregação. Não use lote com esses casos antes de ensinarmos o tratamento.
- `Não Respondida`, ausência de resultados, dados ambíguos, sessão expirada ou falha de leitura interrompem a execução para conferência. Ausência de imagem **não** é bloqueio negativo.
- Arquivo PDF já existente não é sobrescrito. Se esse caso ocorrer, o programa para na janela de salvar para revisão manual.
- O menu precisa estar fechado antes de iniciar. O navegador deve estar no monitor principal; a janela Salvar como deve mostrar uma pasta local ou sincronizada acessível no Windows.
- Não há retomar lote/erros persistente nesta beta. No mesmo programa, Executar selecionados permite testar novamente linhas sem conclusão; os concluídos são pulados. Após uma falha, feche manualmente menus/janelas pendentes e restaure o Sisbajud antes de tentar novamente.
- O botão Parar e mover o mouse para um canto da tela interrompem o motor. Não usar mouse/teclado durante a execução.
- O tempo exibido corresponde à execução atual. Ainda não replica os controles completos de tempo/retomada do integrado.

## Verificação desta entrega

- Compilação dos módulos Python.
- 25 testes: reconhecimento visual/textual, regras, planilha e encadeamento do motor com substitutos, incluindo limites monetários, número quebrado em duas linhas, recusa de múltiplas ordens, cor desconhecida e falha no PDF sem falso sucesso, gravação na mesma pasta e preservação de arquivo existente.
- Teste gráfico com Tk real: carregamento, seleção múltipla, eventos, erro preservando classificação, exportação, janela de calibração e três tamanhos de tela.
- **Não foi executado na sessão real do Sisbajud do usuário.** Reconhecimento visual, OCR dos valores, abertura da aba PDF e janela nativa Salvar como precisam do primeiro teste no Windows.

Testes locais: `python -m unittest discover -s tests -p "test_re*.py" -v`. Teste gráfico: `python tests/test_interface.py`, em ambiente com display.

## Correção 0.1.1 — aba Busca por filtros de pesquisa

O histórico do primeiro teste apontou “Mais de um alvo encontrado: filtros” e, em uma tentativa anterior, `ordem`. O critério antigo comparava somente a diferença média de cor: recortes com muito branco podiam corresponder a regiões vazias. A nova busca exige também correlação da estrutura das letras/ícones, rejeita recortes sem contraste e mantém o bloqueio de alvos realmente duplicados.

Para `filtros` e `ordem`, se a imagem for ambígua ou não aparecer após dois segundos, há uma tentativa de OCR local da frase exata. O clique só ocorre se houver uma ocorrência única com posição confirmada pelo OCR. Após clicar na aba, o motor ainda precisa encontrar o campo Número do Processo antes de digitar. Nenhum clique é feito por coordenada presumida nessa alternativa.

**Atualização:** substitua os arquivos do programa pela pasta desta versão e mantenha seu `calibracao.json` e a pasta `imagens/`. Não há novas dependências nem alteração do formato da calibração. Não é preciso recalibrar tudo; um recorte que contenha somente fundo precisará ser refeito. A correção foi verificada com imagens sintéticas e substitutos do OCR; ainda aguarda confirmação na sessão real do Sisbajud.
