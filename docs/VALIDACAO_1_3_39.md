# Validação local — integrado 1.3.39

Inclui Resultado, Transferência e Desbloqueio dentro de Desdobrar ordem. Resultado usa a mesma variável de seleção do robô já implementado; pai e filha ficam sincronizados sem alterar o fluxo. As opções futuras têm variáveis próprias, ficam desabilitadas mesmo após liberar controles e possuem guarda de execução no adaptador do desdobramento. Nenhuma transferência ou desbloqueio foi implementado.

## Verificações

Cinco scripts gráficos passaram com Tk do Windows emulado por Wine:

- test_subopcoes_desdobramento_windows.py: textos/ordem/indentação; opção Resultado executável; futuras indisponíveis; seleção pelo pai e filha; bloqueio durante execução; opções futuras ainda desabilitadas ao finalizar; bloqueio de seleção futura programática antes de acessar o serviço; troca direta com relacionamento; lateral em 1366×850, 1280×800 e 1000×680, incluindo rolagem até os arquivos/botões.
- test_desdobramento_integrado_windows.py: consulta simulada, datas, thread de serviço, retomadas, timer, exportação e dados preservados ao trocar de rotina.
- test_desdobramento_visual_windows.py: cartões, datas, tabela, seleção múltipla, badges e rolagem.
- test_relacionamento_visual_windows.py: aparência, seleção, rolagem e retorno ao SAJ.
- test_rotinas_interface_windows.py: grupos, pais/filhos SAJ, opções indisponíveis, bloqueio durante execução e lateral em janelas menores.

Comparação dos arquivos confirma a preservação dos motores SAJ, relacionamento e desdobramento, incluindo a espera fixa de 5 segundos do relacionamento. No principal mudaram a construção das subopções, a manutenção do estado indisponível e a versão; no adaptador mudaram o título/estado do painel e a guarda das funções futuras. Sem novas bibliotecas, imagens ou calibração.

Os testes de fluxo usam dados fictícios e serviço simulado. Esta revisão de interface aguarda validação do usuário. Os critérios futuros PARCIAL/INTEGRAL sem excesso e IRRISÓRIO são somente planejamento, não regras financeiras executáveis nesta versão.
