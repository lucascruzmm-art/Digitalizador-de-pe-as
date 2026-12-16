# Versão 1.3.99

## Relacionamento: pausa imediata, mesma pasta, três relatórios e Proporção — 1.3.99

No relacionamento, Pausar e o canto superior esquerdo do mouse interrompem a consulta atual. Continuar retoma esse processo e os seguintes na mesma pasta. Resultados concluídos e PDFs são preservados; não consulta novamente os concluídos. Parar encerra a pausa; Iniciar lote começa uma nova execução em outra pasta. As outras funções mantêm seu controle de pausa aprovado.

A pausa é cooperativa: o sinal é imediato e impede iniciar a próxima ação assim que observado. Esperas por elementos e pela certidão verificam o sinal em intervalos curtos; uma chamada de navegador já enviada pode concluir antes de retornar. O processo interrompido fica PAUSADO, sem ser contado como consulta concluída ou erro técnico. Ao continuar, reconstrói a pesquisa na aba escolhida para retomar o documento atual.

Os únicos relatórios XLSX automáticos da execução são RESULTADO_COM RELACIONAMENTO.xlsx, RESULTADO_SEM RELACIONAMENTO.xlsx e RESULTADO_TOTAL.xlsx. O total inclui pendentes, não aptos e erros; as duas partições contêm somente resultados confirmados. Mantém as abas Resultado e Detalhes, documentos como texto e arquivos individuais de controle. Não apaga arquivos de execuções antigas.

Proporção aparece na barra superior da lista e calcula 100 × quantidade SEM RELACIONAMENTO ÷ total de processos da lista, incluindo os ainda pendentes e não aptos no denominador. Lista vazia mostra 0,00%. Atualiza após consulta, carga e remoção. No avulso, aparece no resumo superior.

Verificados 100 testes unitários do componente, o script dos três XLSX, 13 testes do sinal compartilhado e cinco scripts de interface. Incluem pausa por botão/mouse, retomada na mesma pasta, preservação do registro, novo início em outra pasta e proporção em tela menor. O limite permanece vinte tentativas, com intervalos de três segundos. Validação no Sisbajud real pendente; históricos e referência aprovada 1.3.96 preservados.

## Persistência e recuperação

A retomada valida a assinatura da planilha e a pasta de execução antes de acrescentar eventos ao registro existente. Mantém a sequência do diário e só remove uma eventual última linha incompleta. Não recria o diário nem renomeia os PDFs. Históricos anteriores CSV/XLSX continuam legíveis; os três relatórios novos também podem ser utilizados como histórico. Resultado sem relacionamento só entra na partição após certidão validada e salva.

A atualização afeta a pausa imediata apenas no relacionamento. O sinal compartilhado mantém o padrão anterior para SAJ e desdobramento. O contador de tentativas permanece vinte e a espera entre tentativas três segundos.

## Testes

- Cem testes unitários do componente de relacionamento, incluindo seis novos testes de pausa/retomada, pasta, validação da entrada e esperas canceláveis.
- Script dos três relatórios: nomes exatos, zeros à esquerda, proteção contra fórmulas e retomada por XLSX/CSV antigo.
- Treze testes do sinal de execução compartilhado.
- Cinco scripts Tk reais: integrado, espera, exibição em três tamanhos, avulso e nova pausa/proporção. O novo teste usa o botão e o monitor do mouse, valida a retomada do processo atual na mesma pasta e Parar/Iniciar em outra pasta. Os indicadores permanecem visíveis em 1100 × 720.
- Navegador Chromium em páginas fictícias para avisos, consulta, certidão, cadastro inexistente e limite de tentativas.

Não foram executadas consultas reais no Sisbajud nesta validação. A nova pausa é cooperativa e não cancela de forma retroativa uma chamada do navegador já despachada; as esperas de leitura foram fracionadas para observar a solicitação rapidamente. Não promete interromper arbitrariamente uma chamada de sistema operacional.
