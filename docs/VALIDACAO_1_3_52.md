# Validação local — integrado 1.3.52

## Alterações

- Removida a lista fixa de seis juízes da execução. As amostras anteriores foram movidas para tests/nomes_teste.py, usado apenas em testes. A função auxiliar de comparação com uma lista explícita permanece por compatibilidade, mas a execução normal não a chama com nomes cadastrados.
- Localiza o cartão de metadados da ordem, sem depender da tag do rótulo ou de dois-pontos. Lê o campo Juiz Solicitante e remove o sufixo protocolado por. Campos editáveis e painéis bancários ficam fora dessa fonte. Preserva a rolagem externa e interna.
- Se o texto nativo não estiver legível, tenta OCR local no cartão, separando colunas e trechos sobrepostos. Não envia imagens a serviços externos. Não captura com janela de senha aberta. Cache somente positivo, vinculado à imagem atual.
- Digita o nome lido, aguarda a sugestão oficial e exige correspondência do nome completo. A comparação remove acentos, espaços e apóstrofos; preserva a forma exata quando há sugestão correspondente. Ausência ou ambiguidade da opção vira ocorrência, sem seleção por Enter às cegas e sem adivinhação de letras.
- Assinaturas de planos novos normalizam o nome. Assinaturas antigas continuam válidas sem modificar o diário; equivalência entre planos tolera acentuação. Preparação anterior sem salvamento pode revalidar campos editáveis; somente RASCUNHO_SALVO permite retomada de Protocolar sem novo Salvar. Estados de envio incerto não são reenviados.
- Ocorrências de identificação preservam total e classificação já lidos na planilha. Diagnóstico local inclui detalhes da leitura. Continuidade por ocorrência, PDF validado, faixa de irrisório, contas verdes e aprovação final humana foram preservados.

## Evidências

Com PYTHONPATH=tests:/workspace/work/desdobramento_test_deps, em desdobramento_sem_transferencia:

1. test_juiz_sem_cadastro e test_ocr_juiz: 23 casos inicialmente executados. Um caso de OCR em colunas revelou duplicação em recortes sobrepostos; corrigido e aprovado na execução seguinte. Os demais 22 passaram.
2. Caso corrigido de OCR em colunas + test_lote_continuo (14 casos existentes) + test_campo_acao + test_cores_respostas.CoresRespostas: 29 verificações aprovadas.
3. Ausência de sugestão oficial, retomada de preparação sem salvamento e preservação do valor/classificação após erro de OCR: três verificações aprovadas.

Total de 53 cenários distintos aprovados, incluindo 13 casos na suíte nova de juiz sem cadastro e 15 na suíte de lote contínuo. Cobrem nome novo fora da lista antiga, MARCO ANTÔNIO acentuado, apóstrofos, quebras de linha, rótulo sem dois-pontos, nomes conflitantes, nome do banco divergente, rolagem interna, OCR por coluna, sugestão ausente/duplicada, diário anterior, rascunhos, recibos e continuidade após falha. Os casos de fluxo conferem ausência de clique em Aprovar Protocolo.

Testes com Chromium real em páginas fictícias, rede interceptada e OCR simulado. O motor Windows OCR não foi executado nesta máquina Linux; sua implementação foi preservada. Nenhuma ordem judicial real foi emitida. Validação no Sisbajud real permanece pendente. Compilação, preservação dos módulos não alterados e integridade dos arquivos do ZIP verificadas no empacotamento.
