# Validação local — versão 1.3.54

## Causa demonstrada

Os diagnósticos privados mostravam o nome completo e correto em spans sisbajud-label-valor, seguido de (protocolizado por ...). O filtro anterior aceitava apenas protocolado/protocolada; a validação de nome rejeitava o restante entre parênteses e devolvia ausência de nome. O fluxo então recorria ao OCR. A saída capturada pelo OCR tinha palavras incompletas e letras diferentes, por isso não correspondia integralmente ao cadastro.

Reprodução com o texto dos cinco diagnósticos: nome_no_cabecalho na 1.3.53 devolveu None nas cinco páginas. Após a correção, as cinco estruturas HTML foram carregadas em Chromium local, com toda a rede bloqueada: ler_juiz_ocr identificou o nome cadastrado sem chamar o reconhecedor. Três juízes distintos estavam representados. A remoção de controles/scripts no diagnóstico foi preservada; essa é reprodução de texto/estrutura, sem os estilos e a sessão original.

## Alterações

- Regex aceita protocolado, protocolada, protocolizado e protocolizada, tanto no leitor de nomes quanto na função auxiliar de extração. O servidor que protocolou não entra no nome do juiz.
- Nomes continuam sujeitos à lista editável e à sugestão oficial no campo do Sisbajud. Acentos/espaços/apóstrofos são normalizados; não há correção arbitrária de letras do OCR.
- Reconhecimento independente de cada recorte: texto com sufixo/parenteses truncados num recorte não pode consumir o nome do recorte seguinte. Nomes divergentes são tratados como ambiguidade.
- Alternativa de OCR na faixa superior de 600 pixels quando o cartão isolado não identifica o nome. Restaura as rolagens e mascara campos editáveis; mantém bloqueio de captura com senha visível. Falha do motor OCR mantém sua causa na mensagem.
- Cadastro, assinaturas, diário, seleção bancária, conta judicial 1897, aprovação final humana, salvamento/validação de PDF, cores e textos não foram alterados nesta correção. A mensagem de versão distingue a 1.3.54.

## Testes

Em desdobramento_sem_transferencia:

`PYTHONPATH=tests:/workspace/work/desdobramento_test_deps python -m unittest test_protocolizado test_ocr_juiz -v`

20 testes aprovados. Nove novos cobrem as quatro grafias do sufixo, os seis nomes, acento/NBSP, exclusão de protocolador cadastrado, recorte truncado, ambiguidade entre recortes, estrutura com spans separados, alternativa na faixa superior e fluxos completos fictícios de desbloqueio e transferência sem acionar Aprovar Protocolo. Onze regressões de OCR verificam mascaramento, senha, rolagem, sugestão oficial e ambiguidades.

Adicionalmente, cinco reproduções com os HTMLs privados recebidos passaram, sem OCR e sem acesso ao Sisbajud. Esses arquivos e os relatórios com seus dados ficam fora do pacote e do repositório. A nova fixture pública é sintética e usa servidor/processo fictícios.

Não foi executado o motor WinRT neste Linux nem emitida ordem real. O caso separado de dívida indisponível nos diagnósticos não é uma falha de identificação do juiz e não teve a regra de transferência flexibilizada. Os testes/validações históricos da 1.3.53 não foram apresentados como reexecução integral nesta revisão. Compilação e preservação dos módulos fora deste escopo verificadas no empacotamento.
