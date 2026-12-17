# Robô Sisbajud — 1.4.6

- Corrige o caso mostrado no print: `1737481000347` passa a `01737481000347` no documento do executado.
- Restaura um ou dois zeros iniciais em CPF/CNPJ, aceitando a restauração somente se os dígitos verificadores conferirem. Aceita entrada numérica ou texto, inclusive sem máscara no Excel.
- A correção aparece na importação e ao editar o documento na interface. O Excel de origem permanece preservado.
- Aplicado ao Minutar e às Consultas. A consulta de nome usa o documento completo; relacionamento e Minutar mantêm a raiz do CNPJ.
- Retira a adição automática de zeros ao número do processo: o usuário esclareceu que a regra era para documentos.
- Corrige a distribuição do espaço do painel Minutar para manter sua barra horizontal acessível. Colunas conservam larguras legíveis e permitem rolar até Valor da CDA e Resultado.
- Instalador atualizado e publicação estável para o verificador de atualizações.

Testes: documentos com um e dois zeros ausentes, entrada numérica/texto, casos inválidos, preservação do Excel, edição/importação na interface e barra horizontal em três tamanhos de janela. Instalação e interface validadas em Windows. Sem operações judiciais reais nos testes.

## Ícone oficial

PNG original preservado integralmente em recursos/robo_sisbajud.png; ICO transparente nas resoluções 16, 24, 32, 48, 64, 128 e 256. Ícone incorporado ao executável RoboSisbajud.exe, instalador, janela principal e barra de tarefas. Atalhos acessíveis são atualizados somente no ícone, preservando seus destinos e argumentos. Futuras compilações reutilizam automaticamente os recursos oficiais. Capturas de verificação em Windows ficam no artefato Verificacao-icone-oficial-Windows. Nenhum outro elemento da interface foi redesenhado por esta alteração de ícone.
