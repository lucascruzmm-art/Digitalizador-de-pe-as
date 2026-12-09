# Verificação da versão 1.3.30

Data: 09/12/2026. Base aprovada: 1.3.29, commit de código `128c1635ff0001fd9b40a3ad57adbe5eedf7a528`.

## Comportamento implementado

A juntada, com Encerrar pendência desmarcado, verifica a janela nativa de Pendências e Prazos durante a execução, além da busca inicial já existente. A verificação exige título conhecido, janela visível/habilitada e vínculo com o SAJ ativo por proprietário. Envia somente Enter e espera o desaparecimento do diálogo. O bloqueio de reentrada evita múltiplos Enter, e a parada do usuário permanece ativa. A rotina de encerramento selecionada permanece separada.

O leitor de observações prefere Observação e conserva Status como alternativa antiga. Os cabeçalhos Processo e Número do Processo continuam aceitos. O texto mantém espaços, acentos e linhas. Planilhas com Status e Observação separados preservam classificação/código e texto independente, inclusive na edição/revalidação e no relatório combinado.

SEM RELACIONAMENTO é aceito na leitura, validação e edição da juntada, sempre com o código padrão 938; código manual explicitamente editado conserva o comportamento anterior.

## Checks executados

- Compilação dos arquivos Python e conferência SHA256.
- 37 scripts locais: conjunto anterior de 35 regressões, teste de planilhas/SEM RELACIONAMENTO e teste de pendências tardias. Cobrem também sigilo, ausência normal de trabalho, retomada, contadores, resultados, encerramento selecionado, ambiguidade e parada.
- 4 scripts com Tk/Windows emulado: `test_interface_observacao_windows.py`, `test_retomada_edicao_windows.py`, `test_interface_visual_windows.py` e `test_resultado_exportacao_windows.py`.
- O novo teste gráfico usa Excel real, edição da célula, exportação XLSX e cria uma janela nativa de Pendências e Prazos com proprietário de título SAJ simulado. Confirma que Enter fecha o diálogo sem ação de encerramento.
- Imagens, calibrações, petições e a pasta experimental desdobrar_ordens foram preservados, com hashes comparados à árvore anterior antes da publicação.

## Limite da verificação

Os testes nativos usam SAJ simulado no Windows emulado; não há acesso à sessão real do usuário. A versão 1.3.30 aguarda seu teste. A última aprovação registrada continua sendo 1.3.29.
