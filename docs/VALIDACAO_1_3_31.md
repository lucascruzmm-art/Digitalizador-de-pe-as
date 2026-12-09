# Correção 1.3.31 — janela Pendências e Prazos

Base: 1.3.30, commit `044707962a51d25a9d7e131445db16a32d7ae8ed`. Data: 09/12/2026. Aguarda teste do usuário no SAJ real.

A captura isolada não permite concluir a causa exata da falha. Foram corrigidos limites concretos do código anterior: exigia título nativo em uma janela de pelo menos 200×100 pixels, enviava Enter sem conferir o foco e não possuía recurso alternativo Fechar.

A legenda agora pode ser encontrada em uma barra interna pequena; o motor sobe ao contêiner sem tratar a própria janela principal do SAJ como modal. Se não houver legenda nativa, tenta a imagem de pendências já calibrada e confere o contêiner pelo Windows. Exige vínculo com o SAJ ativo, mesmo processo, visibilidade e posição não encoberta.

A leitura de foco usa GetGUIThreadInfo via ctypes, sem depender de uma função opcional do pywin32. Envia Enter apenas com foco dentro do diálogo e sem Confirmar habilitado. Quando o foco é externo ou Confirmar está habilitado, usa diretamente o botão Fechar confirmado. Se Enter não tiver efeito em um segundo, tenta Fechar uma vez, por legenda e controle nativo dentro do diálogo. Não marca caixas, não aciona Confirmar, não envia Alt+C e não registra ação de encerramento. Confirma o desaparecimento em até dez segundos; bloqueios ou ambiguidades preservam a interrupção.

## Testes

- 38 scripts locais passaram, incluindo regressão da versão anterior e novo teste da barra interna/Fechar.
- O novo teste cobre títulos com/sem “e”, barra interna de 32 pixels, foco externo sem Enter, Enter ignorado seguido de Fechar, legenda por imagem existente, Confirmar habilitado, botão Confirmar sem Fechar e botão encoberto.
- `test_interface_observacao_windows.py`: Tk/Windows emulado com planilha Observação, SEM RELACIONAMENTO 938, edição/exportação e fechamento por Enter de um diálogo nativo simulado.
- `test_fechar_nativo_windows.py`: janelas Win32 reais no ambiente emulado, com legenda em controle STATIC de 32 pixels, Confirmar desabilitado, caixa de pendência e botão Fechar. Enter é deliberadamente ignorado. Nas duas variantes de título, somente o comando do botão Fechar foi recebido e a janela fechou.
- Arquivos compilados, SHA256 conferido e árvore do GitHub comparada antes da publicação. Imagens, calibrações, observação e desdobrar_ordens preservados.

