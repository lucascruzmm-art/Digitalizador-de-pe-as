# Integração prevista para Retirar sigilo/Petição

A integração será uma etapa da execução do mesmo processo, alimentada pela mesma linha da planilha do integrado. Não haverá outra planilha, nova digitação do número ou janela avulsa. O formulário avulso serve para desenvolver e validar a rotina.

## Sequência por processo

O integrado lê a linha da planilha, carrega o processo e executa as ações marcadas nessa ordem:

1. Desdobrar ordem de bloqueio, quando a função estiver implementada.
2. Encerrar pendência, na modalidade selecionada e implementada.
3. Juntar PDF.
4. Retirar sigilo das petições.
5. Retirar sigilo da decisão.
6. Liberar peças.
7. Mudar observação usando o STATUS da mesma linha.

Só então segue para a próxima linha/processo. As etapas não selecionadas são ignoradas. Petições precedem a decisão quando ambas as opções estiverem marcadas.

## Entrada e navegação

A rotina receberá o registro já carregado pelo motor integrado, especialmente seu número do processo. Usará a parada, o histórico e os eventos do integrado. Não abrirá a interface avulsa nem repetirá a contagem inicial de cinco segundos.

Com o processo já aberto, abrirá o cadastro de petições, carregará o processo pela seta, percorrerá cada petição, salvará individualmente as retiradas, fechará o cadastro e atualizará os autos uma vez. A etapa da decisão continuará a partir desse estado atualizado.

As imagens/calibragens de petições serão preservadas separadamente das imagens gerais. A adaptação usará o teclado protegido e as pausas do integrado, sem mudar globalmente o tempo das outras funções.

## Resultado e recuperação

O relatório identificará separadamente petições conferidas, sigilos retirados e resultado da decisão. Um erro nessa etapa não deverá repetir a juntada já concluída. A recuperação precisará reconhecer se o cadastro de petições ficou aberto e registrar com precisão as alterações já salvas.

## Situação atual

A interface do integrado foi aprovada. A Beta 7 avulsa foi validada quanto ao fluxo; a velocidade da Beta 8 melhorou no teste do usuário e a retomada da Beta 9 foi mantida; a Beta 10 substitui a leitura dos autos pela conferência do CNJ completo na raiz do cadastro. A opção Petição permanece inativa no integrado até concluirmos essa validação e a adaptação descrita aqui. Desdobrar e Encerrar pendência/Todas também permanecem em preparação.
