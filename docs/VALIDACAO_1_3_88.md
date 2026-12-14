# Versão 1.3.88

O novo log da 1.3.87 mostra a borda agrupada à palavra do foro, formando 1826.0090, enquanto no log anterior havia 1 separado de 826.0090. A regra anterior tratava apenas o glifo estreito separado; não confirmava a palavra agrupada.

A alternativa nova não corta dígitos da string OCR. Com título de autos e primeiro campo identificados no cabeçalho, localiza os dois controles pelos pontos das palavras, exige mesmo PID/raiz do SAJ ativo, retângulos de campos distintos e tamanhos compatíveis. Captura o interior de cada controle, excluindo a margem de borda, amplia a imagem e repete OCR local com limite por chamada. Somente 13+7 dígitos exatos permitem confirmar o número e seguir à confirmação já existente do contêiner dos autos. Verifica foco, visibilidade e estabilidade dos retângulos durante a leitura. Alvo genérico/grande, mesmo controle para ambos e número divergente continuam bloqueados.

O teste simulado executa o método real de reconhecimento visual com a estrutura da linha diagnosticada e verifica os recortes utilizados. OCR simulado dos recortes precisa conferir os valores exatos. Testa divergência no prefixo/foro, mesmo controle, contêiner grande e outro programa. Passaram 49 scripts de regressão. Não foi executado OCR no SAJ real do usuário; o formato/tamanho real dos controles e a leitura dos recortes aguardam validação no ambiente dele. Diagnóstico adicional informa quando um campo ou texto recortado não confere.

Históricos, planilhas XLSX, tratamento de ausência de peças a liberar, funções de sigilo e referência aprovada 1.3.83 preservados. A interrupção temporária do ambiente de desenvolvimento ocorreu antes dos testes; o ambiente reconectou e os testes foram concluídos antes da publicação.
