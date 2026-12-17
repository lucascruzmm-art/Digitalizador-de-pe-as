# Construção e publicação Windows

A versão 1.4.3 é construída no workflow publicar-1-4-3.yml, em Windows x64 com Python 3.11 e Inno Setup. A publicação em Releases só acontece depois dos testes de regras, interface, instalação, reinstalação e preservação dos dados. O executável inclui Python e bibliotecas; Chrome/Edge e acesso normal ao SAJ/Sisbajud continuam necessários.

O instalador é por usuário, sem administrador, com atalhos no menu Iniciar e Área de Trabalho. Código e runtime ficam em %LOCALAPPDATA%\Programs\RoboSisbajud. Dados e calibrações ficam em %LOCALAPPDATA%\RoboSisbajud\Dados\Aplicativo, preservados durante atualizações e desinstalação. Cópias ZIP antigas não são importadas automaticamente.

Ao abrir, o robô consulta Releases estáveis em segundo plano. Commits e pré-lançamentos não notificam. Clicar na versão ou Ctrl+Shift+U consulta manualmente. O download é validado pelo SHA-256 nativo do GitHub antes da instalação. A instalação exige que não haja lote em execução. Um robô antigo precisa já conter o verificador para receber avisos.

Ainda não há assinatura digital do instalador. O Windows pode apresentar aviso de editor desconhecido.
