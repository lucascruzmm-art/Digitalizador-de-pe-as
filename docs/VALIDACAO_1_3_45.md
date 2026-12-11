# Validação local — integrado 1.3.45

## Implementação

Identificação do juiz por imagem, através do OCR WinRT/PowerShell já existente em desdobrar_ordens/ocr_windows.py. Nenhuma alteração nesse leitor compartilhado. ocr_juiz.py contém os seis nomes fornecidos pelo usuário; reconhece correspondência única de tokens normalizados, sem aproximação por distância. Mantém recortes de até 900×600 pixels para ampliação, mascara controles editáveis, bloqueia captura de senha visível, restaura rolagem e limita cache a oito imagens idênticas. Não grava nem transmite essas capturas.

juiz_da_ordem() passa a chamar o OCR antes das ações. criar_plano() encaminha cancelamento. executar_com_pagina() informa versão/caminho e salva diagnóstico local se a leitura falhar. O diagnóstico guarda texto/estrutura e cores das tabelas da ordem, excluindo controles, scripts e atributos executáveis; contém dados da ordem e não é enviado ao GitHub.

Nenhuma mudança nas funções de seleção de Ação, Salvar, Protocolar, senha, diário ou recibo. Demais módulos e motor Resultado preservados por hashes.

## Testes

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_ocr_juiz -v`, em desdobramento_sem_transferencia/.

11 testes aprovados:

- Seis nomes, acentos/apóstrofo e quebra de linha.
- Rejeição de erro OCR, nome ausente da lista, dois nomes, lista vazia/duplicada.
- Recortes ampliáveis e restauração da rolagem.
- Máscara visual do campo editável e impedimento de captura de senha.
- Fluxo completo sem extração DOM do nome: reconhecimento simulado, sugestão do juiz antes dos dois menus Ação, protocolo único e recibo.
- OCR ambíguo impede ações/envio e produz diagnóstico local.

Browser real com dados fictícios e rede interceptada. A resposta do OCR foi simulada, pois o ambiente de teste é Linux: estes testes não comprovam a precisão do mecanismo Windows na página real. Nenhuma ordem judicial real foi emitida. Validação no computador do usuário permanece pendente.
