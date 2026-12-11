# Validação local — versão 1.3.53

## Implementação

- Cadastro local atômico de nomes completos, com seis nomes iniciais e edição em Configurações/Juízes. Snapshot por execução; lista fora do pacote. Normaliza acentos, espaços e apóstrofos, não adivinha letras. O nome deve ser lido na ordem e selecionado na sugestão oficial. Exclui protocolador da correspondência.
- Funções escolhidas passam explicitamente do aplicativo ao serviço Playwright. ContextVar limita as opções à thread e as restaura ao terminar. Somente Resultado usa o leitor aprovado de valores, inclusive vários executados. As operações usam o total superior e as contas verdes, sem soma dos saldos individuais.
- Transferência usa a mesma preparação de juiz/bancos, escolhendo exatamente Transferir valor, com campo de valor preenchido pelo site. Parcial a partir de 150 até abaixo da dívida, integral na igualdade; excesso somente resultado. Decimal para comparações.
- Conta judicial fixa 1897: campos por rótulo/placeholder, seleção nativa quando aplicável ou modal Informar Depósito Judicial. Confere preenchimento e resumo salvo antes do protocolo. Controles/formato não reconhecidos geram ocorrência em vez de presumir a conta. O DOM real dessa etapa não foi inspecionado nesta revisão.
- Assinatura de transferência inclui operação, dívida e conta judicial. Assinaturas anteriores de desbloqueio permanecem compatíveis. Mantém trava por perfil e diário atômico contra duplicação/resultado incerto. Confirmação no modal nativo conforme habilitação do site, sem ler nem preencher senha; nunca clica Aprovar Protocolo.
- Validação do PDF exige processo, protocolo, título de recibo/comprovante e ação compatível. Recibo incompatível é preservado para diagnóstico e não recebe mensagem de sucesso. Recuperação apenas de recibo recebe texto neutro.
- Apresentação comum à tabela e ao Excel. Observação mantém classificação; Resultado recebe textos curtos acordados. Contagem apenas em processos com múltiplas ordens. Estado operacional concluído não significa aprovação final; diário e texto mantêm pendência de conferência.
- Paleta vermelho/laranja/amarelo/verde/azul, com prioridade para excesso e depois maior classificação, inclusive no Excel e nas combinações. Relacionamento, rotinas SAJ, imagens e motor avulso aprovado de Resultado preservados.

## Testes

70 cenários distintos com Chromium em páginas fictícias e OCR/rede simulados. Grupos:

- 16 casos iniciais de cadastro, cores, textos e fluxos, aprovados.
- Cinco verificações complementares (quatro novas e uma repetição após preservar a leitura de múltiplos executados): aprovadas.
- Cinco casos de conta judicial: modal de depósito, múltiplos campos, somente leitura, divergência/ausência de prova e rejeição de conta diferente de 1897.
- Três casos de continuidade após erro de transferência, envio incerto sem repetição e nome incompleto no cadastro.
- Correspondência ignora o nome do protocolador; seis regressões de nomes/acentos/apóstrofos.
- 40 regressões de lote contínuo, OCR, campos Ação e cores das contas. Duas verificações reutilizavam uma asserção antiga sobre a mensagem de versão; a asserção foi atualizada ao novo cadastro e os dois casos foram repetidos. Os demais casos de fluxo mantêm suas verificações.
- Leitura de juiz cadastrado diretamente nos metadados também verificada; recibo recuperado não repete protocolo.

No caso de envio incerto, a fixture foi corrigida para representar abertura direta de /desdobrar e a mensagem curta passou a priorizar conferir protocolo anterior sobre ausência de recibo; o caso foi repetido após ambos os ajustes.

Logs locais fora do pacote: integrado1353_fluxos.log, integrado1353_complementos.log, integrado1353_conta.log, integrado1353_retomada_transferencia.log, integrado1353_nomes.log, integrado1353_regressoes.log e integrado1353_juiz_final.log.

Interface executada com CPython/Tk Windows sob Wine em display local de teste: transferência habilitada, seis exemplos de cores (incluindo combinação), cadastro adicionar/excluir/salvar e acesso por Configurações. Não é Windows nativo. Captura local conferida e não incluída como dado judicial no repositório.

Motor OCR WinRT preservado; não executado nesta máquina Linux. Não houve navegação nem operação no Sisbajud real. A versão aguarda validação do usuário na sessão real. Compilação dos módulos, preservação dos arquivos não alterados e integridade do ZIP verificadas antes da publicação.
