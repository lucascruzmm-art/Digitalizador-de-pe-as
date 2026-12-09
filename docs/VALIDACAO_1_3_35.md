# Verificação da interface 1.3.35

Prévia aprovada pelo usuário: “Aprovado. Pode atualizar a interface.” A aprovação abrange o desenho; a implementação executável 1.3.35 aguarda validação em uso. O funcionamento da 1.3.34 foi aprovado separadamente e permanece como referência.

## Alterações

- Sisbajud primeiro, SAJ abaixo; títulos sem quantidades.
- Quatro cartões com ícones e subtítulos; botões com ícones; seletor de aba branco.
- Tabela neutra, fonte Segoe UI, caixas de seleção gráficas, badges azuis/verdes e seleção azul.
- Os 26 ícones Lucide existentes foram mantidos; acrescentado globo geométrico embutido para o navegador, sem dependência nova.

## Verificações concluídas

Quatro scripts gráficos passaram no Windows emulado:

1. `tests/test_relacionamento_visual_windows.py`: ordem das rotinas, ausência das contagens, cartões e ícones, disposição em três tamanhos (1366×850, 1280×800, 1000×680), badges, seleção múltipla, remoção de indicador após mudança para erro, rolagem e retorno ao SAJ.
2. `tests/test_relacionamento_integrado_windows.py`: alternância com listas isoladas, worker, consulta simulada, retomada só de erros, retomada de pendentes, timer congelado, exportação e entrada preservada.
3. `tests/test_rotinas_interface_windows.py`: controles, títulos, subopções, indisponibilidade dos motores ainda em preparação, bloqueio durante execução e rolagem.
4. `tests/test_interface_visual_windows.py`: interface SAJ, seleção/edição, exclusão múltipla, exportação, badges, métricas e layout. Atualizada a referência da classe SAJ para a composição introduzida na 1.3.34 e a contagem do novo ícone.

Captura da interface real conferida em 1366×768, com dados fictícios. Nenhuma consulta em processo real foi realizada neste ambiente.

Comparação AST: somente a organização do menu na classe de interface do principal foi alterada, além dos rótulos de versão. No módulo de relacionamento, consulta/início, navegador, backend, retomadas, exportação, modelo Excel, exclusão e troca dos modos permanecem equivalentes à 1.3.34; diferenças limitam-se à apresentação e habilitação dos controles visuais.

Hashes: todos os motores SAJ, backend e original recebido de relacionamento, imagens, calibrações, arquivos BAT e requisitos preservados byte a byte. Atualizar somente os dois arquivos de interface não exige instalar bibliotecas ou calibrar novamente.
