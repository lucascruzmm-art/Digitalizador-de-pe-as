# Validação 1.3.75

O log real mostra que a rotina abortava a reabertura por não identificar o editor nativamente. A recuperação retornava ao Esc e o editor permanecia aberto. A correção acrescenta fechamento visual quando o formulário não expõe uma janela nativa própria: identifica título e Fechar, limita a busca à região do editor, confere o mesmo SAJ ativo e exige desaparecimento do título após clicar. Não envia Esc nem fecha a janela principal.

Mantém até três tentativas de preencher/conferir, fechando e reabrindo Editar no mesmo processo entre tentativas. Uma falha persistente não salva texto não conferido; fecha o editor, preserva a ocorrência e prepara a próxima consulta. Se a tela não puder ser recuperada, mantém a pausa técnica.

Testes: 25 testes do editor, 30 de continuidade e 17 de consulta. Ensaio em Windows emulado com identificação nativa do editor desativada, falhas injetadas na colagem, fechamento visual e reabertura no mesmo processo, falha persistente em três tentativas e recuperação integrada antes da edição seguinte. Consulta e seleção são isoladas nesse ensaio e cobertas separadamente. Sem execução no SAJ real; validação do usuário pendente.

Históricos, seleção, bases aprovadas e motores Sisbajud preservados. Manual e diagnósticos privados não são publicados.
