# Validação de exibição 1.3.60

## Escopo

Apresentação adaptável em exibicao_adaptavel.py, aplicada depois de construir a interface existente. Não altera nenhum motor, integração operacional, regra financeira, cadastro ou arquivo de histórico. O arquivo principal recebe somente a versão visual e a inclusão dessa camada de apresentação. A 1.3.59 continua aprovada e disponível pelo commit registrado.

A tabela antes recebia apenas o espaço restante após controles fixos. Em janelas baixas, sua altura podia desaparecer. A apresentação compacta reúne navegador e seletor de aba, substitui cartões por um resumo, reduz espaçamentos e mantém os comandos de rodapé em uma ou duas linhas. Os botões compactos de Modelo/Resultados/Remover acionam os controles originais e espelham seus estados. Ao ampliar, os controles originais voltam. Não muda a escala global do Windows ou do navegador.

## Verificações

- Quatro testes de geometria: área útil de notebook, monitor maior, área menor e origem negativa de monitor, escolha do modo segundo altura/largura/escala.
- Interface Windows emulada em 12 combinações: clientes 1360×560, 1280×640, 1000×560 e 1360×850; escalas de fontes simuladas de 100%, 125% e 150%, aplicadas antes de construir os controles.
- Lista preenchida com 20 linhas fictícias, com tabela visível em todas as combinações; botões de execução dentro da janela. Em largura menor e escala maior, os botões ocupam duas linhas.
- Após redimensionar: seleção, datas, aba e funções preservadas; atalhos acionam os mesmos comandos originais; estados de bloqueio durante execução preservados; alternância entre SAJ e Desdobramento conserva a lista.
- Regressão da interface de período: campos desabilitados quando Sem restrição de período está marcada; datas preservadas ao desmarcar; datas vazias rejeitadas sem a opção; parâmetros do worker simulado e preferências conferidos em duas resoluções.
- Sintaxe de todos os módulos Python, integridade do ZIP e igualdade de todos os arquivos operacionais com a 1.3.59.

Scripts: tests/test_exibicao_adaptavel.py e tests/test_interface_adaptavel.py; o segundo recebe ROBO_TEST_RUNTIME, ROBO_TEST_DEPS opcional e DPI 96/120/144 como argumento. Regressão: desdobramento_sem_transferencia/tests/test_interface_periodo.py.

Nenhuma operação judicial real foi enviada. O teste em Wine/Tk não substitui a conferência visual no notebook e no computador do cartório. A apresentação 1.3.60 ainda aguarda validação do usuário nesses equipamentos.
