# Versão 1.3.95

Inclui a janela Assinar e Liberar os Documentos nos Autos Digitais no fluxo de Liberar peças. O usuário autorizou o botão Assinar e liberar ou Alt+A. O monitor passa a reconhecer esse título somente nas fases da liberação e durante sua recuperação; erro técnico, sessão e conexão permanecem monitorados.

Antes da ação, confirma título, janela ativa, PID, visibilidade e disponibilidade. Se houver um único botão nativo Assinar e liberar habilitado, usa o clique dirigido e conferido pelo leitor Windows. Se o botão não for exposto, usa Alt+A na janela reconhecida. Não contorna botão explicitamente desabilitado e não envia o comando sobre outro programa.

Trata tanto o formulário alternativo imediato quanto o apresentado após o Alt+L anterior. Mantém a espera de gravação de oito segundos depois do comando correspondente. Envia assinatura uma única vez. Formulário persistente resulta em liberação não confirmada, com proteção contra repetir gravação incerta. Recuperação reconhece o formulário para o fechamento específico já existente.

Não altera a assinatura/certificado já selecionado, Sigilo externo ou Polo para consulta.

## Verificação

- 56 scripts passaram.
- Variante direta com Alt+A e com botão nativo.
- Variante após o formulário anterior: Alt+L seguido de Alt+A.
- Janela persistente não confirma sucesso nem recebe outro Alt+A.
- Foco divergente, botão desabilitado e erro de assinatura não recebem comando de assinatura.
- Monitor não dispensa o formulário durante a liberação; fora da rotina ele não é ignorado.
- Testes anteriores de seleção, F12, liberação, recuperação, relatórios e demais funções preservados.

Nova variante não testada no SAJ real. Versão 1.3.94 registrada como aprovada até o fluxo testado pelo usuário. Históricos e versão avulsa Minutar preservados.
