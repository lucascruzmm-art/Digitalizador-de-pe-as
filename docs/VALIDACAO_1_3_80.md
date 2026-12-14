# Versão 1.3.80

O log registra a seleção da transição, Alt+C e fechamento da janela. Em seguida, a abertura inicial insiste por cerca de 20 segundos na confirmação de autos/cabeçalho e registra erro apesar de a transição já estar concluída. A repetição desse caminho leva também à recuperação desnecessária entre processos.

O atalho é restrito à seleção única transicao, com ação concluída e diálogo tratado (pendencias_vistas maior que zero). Nessa condição, sai da espera de abertura dos autos e volta ao Fluxo, prepara Nova pesquisa e limpa o cache de autos para a próxima consulta. Não repete o encerramento. O sucesso depende do retorno do tratamento existente, que confirma o desaparecimento da janela. Ausência de confirmação e ações combinadas mantêm o fluxo anterior de conferência. Falhas na preparação da próxima consulta continuam registradas.

O leitor nativo deixa de chamar de modal a moldura principal da janela de consulta já conhecida do mesmo SAJ. Diálogos independentes continuam monitorados; não foi criada exceção genérica por texto de título.

Testes simulados exercitam a abertura real do método com conclusão detectada no primeiro ciclo, ausência de espera/leitura desnecessária do cabeçalho, pipeline integrado com Nova pesquisa sem Limpar, exclusão de funções combinadas e de casos não confirmados, moldura principal e modal de erro. Passaram também 30 testes de continuidade, testes da espera mínima após F12 para os outros modos e retentativas de liberação. Sem operação no SAJ real; validação do usuário pendente.

Mantém interface, históricos, motores financeiros, dispensa de pendências nas outras funções e referência aprovada 1.3.79.
