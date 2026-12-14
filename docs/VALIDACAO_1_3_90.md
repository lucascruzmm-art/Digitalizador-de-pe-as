# Versão 1.3.90

## Problemas e correções

A ausência do painel de liberação não era reconhecida porque a conferência antiga dependia da imagem do Limpar da Digitalização. O erro iniciava uma recuperação com a mesma dependência, acumulando intervalos de seis segundos.

Agora a árvore superior ampliada é conferida pelos controles da página de autos já reconhecida, sua altura e posição; outra árvore inferior ou legenda do painel de liberação impede concluir ausência. O fluxo existente continua verificando o grupo Peças sigilosas depois de rolar. Ausências geram resumos normais e a limpeza ocorre no rodapé dos autos, pelo comando nativo ou texto visual exato na faixa inferior. Confere campo Processo vazio antes de continuar, com pequenas verificações enquanto o SAJ limpa, sem intervalo fixo de seis segundos.

Sem Juntada selecionada, a primeira abertura permanece Fluxo de Trabalho → Pesquisar → F12. As seguintes usam o campo Processo dos mesmos autos. A limpeza da Digitalização permanece restrita ao contexto próprio de juntada.

Na petição, a desmarcação havia ocorrido, mas a imagem de Salvar habilitado não era encontrada. O integrado consulta também o comando nativo Salvar no rodapé do cadastro e seu estado habilitado, mantendo o protocolo e a caixa desmarcada como condições prévias. Confere o estado inativo depois da gravação.

Se o alvo não aparecer em três leituras, o atalho Alt+S é enviado uma única vez, somente com cadastro ativo, mesmo processo confirmado, mesma identidade da petição, mesmo protocolo e caixa desmarcada. Quando usado, a petição é retirada da seleção e recarregada; somente o mesmo protocolo com caixa desmarcada confirma a retirada antes de incrementar o total salvo. Não repete a gravação quando o resultado for incerto.

## Verificação

- 51 scripts de regressão passaram.
- Novo cenário executa duas linhas consecutivas com ausência em cada combinação: Petições; Decisão; Petições + Decisão; ambas + Liberação; Liberação.
- Confere ausência sem imagens da Digitalização e sem recuperação, rejeita árvore curta, painel inferior presente ou janela encoberta.
- Salvar nativo independe da imagem, distingue habilitado/inativo e rejeita outra janela.
- Alt+S único; identidade/protocolo divergentes, caixa marcada, cadastro ausente ou comando nativo desabilitado impedem o atalho. Recarregamento com sigilo marcado ou indeterminado não confirma a retirada.
- Rotas aprovadas de Fluxo, autos e juntada continuam cobertas pelos testes existentes.
- Controles reais do Windows em ambiente emulado: árvore ampliada confirma ausência, clique físico em Limpar esvazia o campo e clique físico em Salvar sem imagem desabilita o botão. O hit-test no pai de um botão inativo também é reconhecido, sem autorizar cliques nesse estado.

Históricos preservados. Referência aprovada 1.3.83. Revisão pendente de validação no SAJ real.
