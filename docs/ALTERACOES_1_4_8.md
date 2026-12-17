# Robô Sisbajud — 1.4.8

Corrige a falha em cascata do Minutar: um processo que falhava ao salvar podia deixar o cadastro aberto e fazer as linhas seguintes falharem sem preenchimento.

- Confere o botão Nova antes de preencher cada processo. Se necessário, reabre a lista mesmo quando a URL já é /minuta.
- Até três tentativas por linha para erros recuperáveis. Após esgotar as tentativas, registra a ocorrência e prepara a tela para a linha seguinte.
- Reconhece explicitamente “O réu informado não é parte do processo”. Nova tentativa de Salvar só é permitida quando o site rejeitou explicitamente o comando e o cadastro do mesmo processo continua confirmado. A pesquisa de CNPJ permanece pela raiz.
- Salvamento ou protocolo sem resposta não são reenviados. O robô tenta confirmar o detalhamento existente e retoma a etapa pendente; se não puder confirmar, registra pendência de conferência e segue com as outras linhas.
- Juiz selecionado por nome normalizado (acentos, caixa, espaços e tratamentos); aceita abreviação intermediária ou pequena variação somente com correspondência única e conservadora. Ambiguidades não são escolhidas automaticamente.
- Juiz preenchido de uma vez; espera pela seleção concluída em vez de pausa fixa. Vara/Juízo 76834 continua digitada com eventos de teclado, agora com intervalo de 20 ms e conferência do campo mesmo após atualização do DOM.
- Relatório XLSX acrescenta Tentativas, Etapa, Motivo, Juiz no Sisbajud e Executado no Sisbajud.
- Preserva pausa/retomada, bloqueios por falecimento/falência, aviso de recuperação judicial, documentos, planilha de origem e ícones aprovados.

Validação: testes de lote, retomada sem duplicação, rejeição explícita, três tentativas no mesmo processo antes de avançar, pausa, seleção ambígua e Playwright real contra páginas simuladas. Compilação e instalação em Windows. Nenhum procedimento judicial real executado nos testes. Linhas sem documento ou valor continuam dependendo de correção dos dados de entrada.
