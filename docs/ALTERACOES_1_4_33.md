# Robô Sisbajud 1.4.33

No modo Juntada + Sigilo/Liberação, uma tentativa incompleta de retirar sigilo não deve fechar a Digitalização e mudar para Fluxo/Autos.

- Recuperação conserva a Digitalização aberta, fecha apenas o cadastro auxiliar e reconfirma o processo antes de atualizar a árvore e retomar a função pendente. Se a Digitalização já não existir, prepara sua reabertura sem consultar pelo Fluxo e sem repetir juntada confirmada.
- F5, decisões e liberação continuam na Digitalização quando executados com Juntada. A rotina sem Juntada mantém o Fluxo/Autos; Observação conserva sua consulta própria.
- O caminho visual do protocolo também funciona quando o controle expõe uma legenda ou texto não reconhecido. Não se exige texto vazio para conferir a imagem.
- Mantidas as verificações de processo/petição, estabilidade, caixa desmarcada e salvamento individual. Liberação continua bloqueada quando o sigilo não foi concluído.
- Testes de recuperação no mesmo contêiner e de duas petições desmarcadas/salvas individualmente. Janelas nativas do Windows simuladas, sem acesso ao SAJ real.
