# Robô Sisbajud — 1.4.3

- **Consultas:** colunas separadas **Relacionamento** e **Nome**, com nome esperado, nome encontrado e detalhes. Contadores das duas consultas e caixas padronizadas em azul.
- **Duas pesquisas:** quando ambas as opções estão marcadas, consulta relacionamento pela raiz do CNPJ e nome pelo CNPJ completo. Cada resultado é preservado mesmo se a outra consulta falhar. Para CPF, mantém os onze dígitos. As regras de tentativas e recuperação do Relacionamento também atendem à consulta de nome.
- **Pausa entre pesquisas:** retoma apenas o que ficou pendente; não repete uma certidão já salva.
- **Todas as tabelas:** caixas de seleção, cabeçalho para marcar todos, intervalo com Shift e adição de intervalo com Ctrl. Campos editáveis com clique, dois cliques ou F2; Enter/Tab ou saída do campo salva, Esc cancela. O Excel original é preservado.
- **Planilhas:** aceita `num_proc` como Processo e `doc_exec` como Documento. No Minutar, as seis colunas podem aparecer em qualquer ordem, identificadas pelos cabeçalhos; cabeçalhos obrigatórios ausentes ou ambíguos são sinalizados.
- **Minutar:** utiliza sempre a raiz do CNPJ; CPF completo. Preenchimento instantâneo com conferência do valor aceito, sem digitação gradual.
- **Impedimentos:** FALECIDO/FALECIDA e MASSA FALIDA/FALÊNCIA impedem minuta e protocolo, com resultado registrado. Verifica o nome informado e o retornado pelo site.
- **Recuperação judicial:** aceita variações como REC. JUDICIAL, prossegue e registra a informação no resultado. A expressão não cria uma falsa divergência do nome base.
- **Erros do Sisbajud no Minutar:** até três tentativas no mesmo processo antes do envio. Persistindo o erro, registra, atualiza a página e segue a lista. Comando de salvar/protocolar já enviado sem confirmação continua pendente de conferência; não reenvia automaticamente.
- **Instalador:** Windows x64, com Python e bibliotecas incluídos, atalhos e preservação dos dados desta instalação. Publicação estável permite aviso e download nas instalações que já têm o verificador de atualizações.

Validação com páginas simuladas: consultas independentes, falhas, retomada parcial, nomes impeditivos, recuperação judicial, CNPJ raiz, protocolo/PDF fictícios, planilhas, persistência e proteção contra reenvio. Nenhuma operação judicial real realizada nos testes.
