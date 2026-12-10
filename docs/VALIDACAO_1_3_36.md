# Validação local — integrado 1.3.36

Integra o motor de desdobramento sem transferência 0.1.7 aprovado pelo usuário, sem alterar suas funções. Somente imports em motor.py, planilhas.py e servico.py foram adaptados para execução tanto direta quanto como pacote. O módulo integracao_desdobramento.py acrescenta a interface, usando o tema e os controles do principal.

## Verificações executadas

- 17 testes de regras/planilhas e de validação/preservação de PDFs passaram: `PYTHONPATH=tests python -m unittest test_regras_e_planilhas test_pdf_titulos test_pdf_rejeitado -v`, dentro de desdobramento_sem_transferencia/.
- Um teste de serviço importado como pacote passou com Chromium e CDP reais e todas as requisições interceptadas: `python -m unittest discover -s tests -p test_desdobramento_pacote_cdp.py -v`. Duas ordens para um processo, títulos diferentes de PDF, nova consulta por protocolo, arquivos originais individuais, classificações separadas, próximo processo e preservação da aba de relacionamento/navegador.
- Oito scripts gráficos passaram com Tk do Windows emulado por Wine: test_desdobramento_integrado_windows.py, test_desdobramento_visual_windows.py, test_rotinas_interface_windows.py, test_relacionamento_integrado_windows.py, test_relacionamento_visual_windows.py, test_metricas_interface_windows.py, test_interface_observacao_windows.py e test_ignorar_erros_interface_windows.py.
- A nova interface foi exercitada em 1366×850, 1280×800 e 1000×680: datas, cartões, tabela, badges, seleção múltipla, rolagem e retorno ao painel SAJ. Testes com serviço simulado verificaram thread separada, período obrigatório, arquivo conferido, bloqueio de controles durante execução, retomada apenas dos processos esperados, resultados preservados, timer, relatório de três colunas e isolamento entre os três modos.
- AST: todas as funções/classes de motor.py, regras.py, planilhas.py, servico.py e navegador.py são idênticas às do avulso aprovado. No principal, somente textos de versão e a composição do novo adaptador foram alterados. Motores SAJ, integração e motor de relacionamento, dependências, BATs e imagens foram preservados.

Os testes automatizados usam dados fictícios. Nenhum PDF real ou dado de processo recebido no chat foi incluído no pacote. A aprovação do avulso não é apresentada como aprovação da integração: a 1.3.36 ainda deve ser validada pelo usuário no Sisbajud real.
