# Verificação 1.3.32 — título antes de Enter

Base: 1.3.31 (`5871c3e8be6a75c4d6ba54e375e32c10518d6bd8`). Data: 09/12/2026. Validada pelo usuário em 09/12/2026: “Versão validada”. Código validado: `477d2cbb962fe3e49c20109c595bd0703fcff129`.

## Mudança

O usuário informou que 1.3.31 não fechou a janela e propôs clicar na legenda antes de Enter. A nova tentativa visual é executada antes da rota nativa anterior. Usa as referências existentes do título, retira as bordas claras e a largura vazia quando possível e exige um único título. O clique é calculado a partir do reconhecimento, sem coordenada absoluta copiada da captura.

Após o clique, aguarda ativação, verifica se a legenda continua visível e confirma processo/raiz ativa do SAJ antes de enviar Enter uma vez. A ausência posterior da legenda confirma a saída. Mudança para outro aplicativo bloqueia a tecla. Se Enter não surtir efeito, tenta Fechar pela rota existente sem repetir Enter. Quando apenas o título nativo é reconhecido, também clica na legenda antes da verificação do foco.

O monitor só atua na juntada sem Encerrar pendência selecionado. O motor não seleciona caixas de pendência nem registra ação de encerramento. A rota anterior para Encerrar pendência selecionado permanece preservada. Reconhece também prefixos de janela SAJ/PG5.

## Verificações

- 39 scripts locais passaram, incluindo o conjunto anterior e `test_ativar_titulo_antes_enter.py`.
- O teste dedicado verifica ordem clique/Enter/saída, painel interno com a mesma raiz do SAJ, bloqueio de outro aplicativo, Enter único e títulos duplicados. A imagem `pendencias.png` distribuída foi usada para testar a busca de seu texto em barra mais estreita; os arquivos de calibração não foram modificados.
- `test_ativacao_titulo_windows.py`: painel Win32 real no ambiente emulado, com foco inicial no proprietário. O controle de legenda precisa receber um clique real antes de o painel aceitar Enter. O registro de eventos confirmou título → Enter → destruição, sem comandos de Confirmar ou caixa de seleção. A posição da legenda foi fornecida pelo controle nativo para isolar esse teste da renderização de fontes; o reconhecimento por imagem foi testado separadamente.
- `test_interface_observacao_windows.py`: interface, edição/exportação de Observação e código 938, com legenda interna clicável para testar o fechamento em Tk/Windows emulado.
- `test_fechar_nativo_windows.py`: regressão com Enter deliberadamente ignorado e fechamento pelo botão Fechar nativo.
- Compilação Python, SHA256 e comparação de todos os blobs da árvore antes da publicação.

As janelas dos testes técnicos acima simulam o SAJ. Posteriormente, o usuário validou a versão 1.3.32 no fluxo testado e ela passa a ser a última versão aprovada. O registro de aprovação não altera o código nem amplia a homologação para combinações não testadas.
