# Robô Sisbajud — 1.4.9

Corrige a seleção do Juiz solicitante que podia ficar sem avanço após preencher o nome.

- Substitui a varredura dos menus da página por uma leitura atômica da lista ligada ao campo do juiz, sem esperar o texto de itens que desaparecem.
- Prioriza aria-controls/aria-owns; aceita painéis de autocomplete antigos, sugestões com div/span e listas próximas ao campo. Menus externos não são candidatos.
- Mantém comparação nominal conservadora e seleção única, com timeout limitado para clicar e confirmação de que a lista fechou.
- Registra o início da busca e, em caso de falha, as opções lidas, antes das tentativas de recuperação já implementadas.
- Preserva pesquisa de CNPJ pela raiz, Vara/Juízo 76834 rápida, três tentativas por linha, proteção contra duplicar salvamento/protocolo e ícones aprovados.

Validação com Playwright real em páginas simuladas: lista com os cinco magistrados da referência, menu lateral com nome duplicado, sugestões div/span sem role, lista ligada por aria-controls fora da posição do campo, normalização de nomes e regressões de recuperação. Instalação e interface em Windows. Não houve execução judicial real nos testes.
