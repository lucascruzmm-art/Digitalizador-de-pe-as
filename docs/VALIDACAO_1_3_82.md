# Versão 1.3.82

O log confirma o uso da 1.3.81 e o mesmo timeout após F12. A correção anterior ainda exigia identificar a janela e o campo Processo dos autos antes de constatar ausência. Esses requisitos impediam a saída antecipada na instalação do usuário.

No modo transição isolada, a consulta pelo Fluxo já precisa estar confirmada antes de F12. Após a breve abertura existente, a constatação de ausência verifica o processo SAJ conhecido, a raiz da janela de consulta, o foco no mesmo programa e a inexistência de modal bloqueador. Não lê novamente janela/campo/número dos autos. Faz a conferência final de pendência e registra a ausência como resultado normal, retornando ao caminho de Nova pesquisa da 1.3.80. Não converte outro programa, janela desabilitada ou modal de erro em ausência.

Teste simulado reproduz a indisponibilidade de janela, campo e CNJ dos autos e executa o método real de consulta após F12: registra ausência sem chamar os reconhecedores de autos e sem esperar o timeout de 20 segundos. Outros casos: processo externo ativo, janela bloqueada, modal, espaço de trabalho dos autos, pendência tardia e modo combinado. Passaram também os cenários de transição isolada e 30 testes de continuidade. Sem operação no SAJ real; validação do usuário pendente.

Históricos, interface, referência aprovada 1.3.79 e motores de outras funções preservados.
