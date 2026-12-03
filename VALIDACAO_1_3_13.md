# Validação técnica — Integrado 1.3.13

Data: 03/12/2026. Código examinado: `acf4180a6ec5ef189f978466db77266bcb47f030`.

## Resultado

**27 de 27 testes passaram.** Os 110 arquivos publicados no GitHub corresponderam aos hashes Git da versão local examinada; os 109 arquivos relacionados no SHA256SUMS.txt passaram na conferência SHA-256. Todos os fontes Python foram compilados para verificar sintaxe.

- 25 testes automatizados locais do integrado e do motor de petições: passaram.
- Interface Tkinter em Windows emulado (Wine): passou nas resoluções previstas pelo teste.
- Árvore nativa SysTreeView32 em Windows emulado (Wine): passou.

## Cenário reportado: sem sigilo, com peças para liberar

O teste percorreu a abertura com F12, a conferência do CNJ pelas duas caixas nativas do cabeçalho (sem raiz visível e sem depender do OCR), a ausência de Peças sigilosas, a dispensa de Cadastro/cadeado, a rotina real de Liberar peças com Alt+L e a limpeza para o próximo processo. As respostas do SAJ foram simuladas. Foro errado, título de outra tela, campos encobertos e outro programa foram rejeitados.

Também passaram testes de espera mínima de dois segundos após F12, tentativa única de F12/pesquisa, alternativa por OCR, escolhas independentes das ações, ordem no mesmo processo, juntada isolada e combinada, F5 único e espera de atualização, seleção da decisão e cadeado, popup de Pendências no Cadastro, observação, texto integral e retomada das petições após salvar, inclusive com nomes repetidos.

## Limites da validação

O SAJ real do usuário não está acessível neste ambiente. Os testes locais simulam suas respostas; Wine verifica componentes locais de Windows e não substitui o SAJ. Este relatório **não declara a versão aprovada no SAJ**, nem aprova todas as combinações de funções. A última aprovação do usuário permanece a **1.3.8 para Petição + Decisão**. A 1.3.13 continua pendente de teste no SAJ para as alterações posteriores e para as demais combinações.

Nenhum código, imagem ou calibração foi alterado durante esta validação.

## Scripts executados

- `peticoes_sigilosas/tests/test_arvore_beta7.py`: passou.
- `peticoes_sigilosas/tests/test_beta5.py`: passou.
- `peticoes_sigilosas/tests/test_inicio_beta6.py`: passou.
- `peticoes_sigilosas/tests/test_janela_beta13.py`: passou.
- `peticoes_sigilosas/tests/test_processamento_beta14.py`: passou.
- `peticoes_sigilosas/tests/test_reconstrucao_beta12.py`: passou.
- `peticoes_sigilosas/tests/test_retomada_beta9.py`: passou.
- `peticoes_sigilosas/tests/test_selecao_beta11.py`: passou.
- `peticoes_sigilosas/tests/test_tempos_beta8.py`: passou.
- `tests/test_atualizacao_apos_peticoes.py`: passou.
- `tests/test_cabecalho_sem_sigilo_com_liberacao.py`: passou.
- `tests/test_cadastro_f5_decisao.py`: passou.
- `tests/test_consulta_observacao.py`: passou.
- `tests/test_decisao_cadeado_sem_trava_azul.py`: passou.
- `tests/test_disponibilidade_autos_decisao.py`: passou.
- `tests/test_escopo_pecas_sigilosas.py`: passou.
- `tests/test_espera_primeiro_f12.py`: passou.
- `tests/test_integracao_peticoes.py`: passou.
- `tests/test_ocr_saida_grande.py`: passou.
- `tests/test_presenca_sigilo_e_pendencias_cadastro.py`: passou.
- `tests/test_reconhecimento_autos.py`: passou.
- `tests/test_rotas_fluxo_autos.py`: passou.
- `tests/test_selecao_decisao_tema.py`: passou.
- `tests/test_texto_observacao.py`: passou.
- `tests/test_virtual_e_pendencias.py`: passou.
- `tests/test_interface_acoes.py`: passou em Windows/Wine.
- `tests/test_filtro_arvore_windows.py`: passou em Windows/Wine.
