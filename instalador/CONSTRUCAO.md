# Instalador piloto 1.4.1 — Windows x64

A construção em `.github/workflows/instalador-piloto.yml` usa Windows e Python 3.11, instala `requirements.txt`, copia o runtime completo e compila o instalador com Inno Setup 6. O usuário final não instala Python nem executa pip. Chrome ou Edge e o acesso normal ao SAJ/Sisbajud continuam necessários.

O instalador é por usuário, sem administrador, com atalhos no menu Iniciar e Área de Trabalho. Código, bibliotecas e recursos ficam em `%LOCALAPPDATA%\Programs\RoboSisbajud`. Dados e calibrações da instalação ficam em `%LOCALAPPDATA%\RoboSisbajud\Dados\Aplicativo`; não são removidos pela desinstalação. Pastas de relatórios escolhidas pelo usuário continuam externas. Dados de uma cópia ZIP antiga não são importados automaticamente.

Ao abrir, o robô consulta Releases do repositório em uma thread, sem bloquear a interface. Apenas uma Release estável, mais recente, com instalador EXE e digest SHA-256 publicado pelo GitHub gera aviso. Commits e pré-lançamentos não notificam. Ctrl+Shift+U permite consultar novamente. Falta de conexão no início não impede usar o robô.

O botão Baixar atualização baixa em segundo plano e verifica tamanho e SHA-256 antes de oferecer a instalação. Arquivos parciais são descartados em caso de falha. A instalação só inicia sem rotina em execução. O robô fecha após abrir o instalador; ao concluir, o instalador oferece abrir o aplicativo novamente.

A branch `instalador-piloto` gera um artefato para testes e não publica Releases. Depois da validação em uma máquina real do cartório, o EXE aprovado deverá ser anexado a uma Release estável com tag `v1.4.1`. A consulta automática só começa a funcionar nas cópias que já contêm este módulo.

O workflow executa testes de atualização, instala o EXE silenciosamente em uma pasta temporária, abre a interface pelo Python incluído, reinstala e desinstala, verificando dados sentinela. Isso não substitui validar automação real do SAJ/Sisbajud e políticas de instalação do cartório. O instalador ainda não tem assinatura digital; o Windows pode apresentar o aviso de editor desconhecido.
