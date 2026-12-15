# Versão 1.3.98

Reduz apenas o limite do relacionamento de cem para vinte tentativas no total por processo, incluindo a primeira. Mantém intervalo de três segundos, até dezenove intervalos. Ao atingir vinte falhas, registra LIMITE DE TENTATIVAS com o último motivo e segue para o próximo processo. Sucesso na vigésima é aceito. Reconstruções temporariamente malsucedidas também consomem o limite. Erros de documento/cadastro que já seguiam imediatamente permanecem assim.

Atualiza os testes existentes de limite, sucesso na última tentativa, reinício do contador e continuação para a próxima linha, incluindo o fluxo Playwright em página fictícia e saída XLSX. Não altera funções SAJ, históricos, interface ou Minutar avulso. Referência aprovada 1.3.96 preservada; leitura dos autos introduzida na 1.3.97 continua aguardando validação.
