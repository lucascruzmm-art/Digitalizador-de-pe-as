# Validação local — versão 1.3.57

## Escopo confirmado

O usuário identificou as respostas amarelas 98 Não-Resposta como impedimento do protocolo e autorizou selecionar Cancelar em todas, inclusive nos negativos, exceto integral com excesso. Em esclarecimento explícito, determinou que somente Resultado não cancele: a regra vale quando Desbloqueio ou Transferência está marcado. Agência 1897 e desbloqueio continuam aprovados no fluxo já testado; transferência completa ainda aguarda validação real.

## Implementação

- Novo módulo lê o resultado da última linha de cada tabela bancária usando textContent, inclusive em painéis recolhidos. Reconhece exatamente 98 Não-Resposta/Não-Resposta normalizado. Não usa uma resposta 98 histórica quando há resposta atual diferente. Cor amarela é referência visual; o código/resultado orienta a ação.
- Expande painéis de não-respostas somente na preparação dos modos financeiros, escolhe Cancelar individualmente e confere o texto selecionado. Não aciona Retirar nem Cancelar ordem/botão global. Cinzas sem bloqueio e sem não-resposta continuam fora das ações.
- IDs de painel podem vir do próprio painel, aria-controls do cabeçalho ou região de conteúdo do Material. Quando o ID está no corpo recolhido, resolve primeiro seu painel visível, evitando exigir visibilidade do corpo antes de abri-lo. Identidade ambígua é rejeitada.
- Assinatura incorpora instituições de não-respostas; planos anteriores sem essa lista mantêm o formato anterior. Revalida o plano e impede seleções fora das contas verdes/98 registradas. Rascunhos com cancelamentos exigem comprovação Cancelar nas instituições correspondentes.
- Excesso retorna para PDF sem preparar ações. Somente Resultado mantém retorno de consulta/PDF sem plano financeiro nem cancelamentos.
- Negativos e categorias cuja operação de valor não está selecionada podem gerar plano exclusivamente administrativo. Salva o PDF original, cancela não-respostas, salva/protocola e valida recibo de cancelamento separadamente. PDF original fica como documento principal; recibo em recibos_cancelamento. Coluna Resultado preserva os rótulos originais, sem afirmar desbloqueio ou transferência de valores.
- Recibo administrativo exige processo/protocolo, título de recibo/comprovante e ação Cancelamento. Retomada copia PDF original e recibo para a nova execução sem reenviar. Histórico e parada por resposta incerta permanecem como antes.
- Confirmação de depósito pode deixar Salvar ativo em vez de liberar diretamente Protocolar. Aguarda o estado nativo e, se necessário, permite um único Salvar no fluxo normal. Quando Protocolar já está ativo, mantém a proteção contra repetir Salvar. Se o Salvar observado criar outro ID de minuta, vincula a confirmação da agência após conferir processo/protocolo e origem; não aceita prova de outra ordem. Não clica Aprovar Protocolo.

## Testes

53 casos distintos aprovados:

- 16 na suíte de não-respostas: irrisório; parcial; integral; excesso sem ações; somente Resultado sem cancelamento; negativo administrativo; parcial sem transferência; irrisório sem desbloqueio; Salvar após depósito; mudança de ID da minuta após Salvar com confirmação de agência preservada; retomada só de recibos; resposta atual prevalecendo sobre 98 histórico; menu Material Cancelar sem Retirar; assinatura; retomada de cancelamento puro; corpo recolhido identificado pela região Material.
- Nove regressões de nome com protocolizado por.
- Dez de depósito/agência, incluindo diário antes de confirmar e resposta incerta sem repetição.
- Dez de digitação/campo e histórico removível.
- Oito de controles Ação/material e ambiguidade.

Logs locais: integrado1357_nao_respostas.log, integrado1357_controles_cancelamento.log, integrado1357_regressoes.log e integrado1357_identidade_paineis.log. A identificação por ID de corpo recolhido foi corrigida após o teste demonstrar que não se deve exigir sua visibilidade antes de abrir o painel; o caso e oito regressões de Ação foram repetidos e aprovados.

Reprodução somente de leitura dos dois HTMLs privados recebidos anteriormente: identificou zero não-respostas no primeiro e cinco no segundo. A sanitização remove aria-controls; o ID da região Material permanece e foi usado como alternativa. Os cinco campos Ação das não-respostas também foram localizados no HTML recebido, sem clique ou alteração. Nenhum diagnóstico/documento privado foi publicado.

Páginas financeiras e rede são fictícias/interceptadas. Não houve operação no Sisbajud real nesta revisão. Resta validação do usuário da nova etapa. Motores de SAJ, relacionamento, avulso Resultado, reconhecimento de juiz, digitação da agência, cores e interface preservados fora dos pontos documentados. Compilação, arquivos não alterados, hashes e ZIP verificados no empacotamento.
