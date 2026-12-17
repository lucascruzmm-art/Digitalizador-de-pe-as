"""Orquestra Excel + motor recebido na mesma thread do Playwright."""
import copy,csv
from collections import defaultdict
import tempfile
from pathlib import Path
if __package__:
    from . import sisbajud_core as core
    from .planilhas import escrever_csv_core,exportar_excel,aplicar_snapshot,revalidar
    from .navegador import verificar_conexao,escolher_pagina,preparar_pagina
    from .persistencia import Armazenamento, ler_registro, recuperar_execucao, assinatura
else:
    import sisbajud_core as core
    from planilhas import escrever_csv_core,exportar_excel,aplicar_snapshot,revalidar
    from navegador import verificar_conexao,escolher_pagina,preparar_pagina
    from persistencia import Armazenamento, ler_registro, recuperar_execucao, assinatura


def executar_com_pagina(page,registros,pasta_base,*,processos=None,historicos=(),cancelar=lambda:False,evento=lambda tipo,dados:None,ignorar_historico_processos=(),retomar_pasta=None,consulta_nome=False,consulta_relacionamento=True):
    dados=copy.deepcopy(registros)
    for registro in dados:
        revalidar(registro)
        if consulta_nome:
            registro.update(consulta_nome=True,consulta_relacionamento=consulta_relacionamento)
            if not registro.get('nome_esperado','').strip():raise ValueError('Preencha a coluna Nome do executado em todas as linhas.')
    if retomar_pasta:
        pasta_validada=Path(retomar_pasta).resolve()
        if pasta_validada.parent!=Path(pasta_base).resolve():raise ValueError('A pasta da retomada não pertence à pasta de resultados.')
        cabecalho,_=ler_registro(pasta_validada/'REGISTRO_RELACIONAMENTO.jsonl')
        if cabecalho.get('assinatura')!=assinatura(dados):raise ValueError('A planilha mudou; inicie outro lote.')
        historicos=tuple(historicos) or (str(pasta_validada/'REGISTRO_RELACIONAMENTO.jsonl'),)
    escolhidos=set(processos) if processos is not None else {r['processo'] for r in dados}
    # Uma seleção inclui todas as linhas do processo: não contornar a regra de múltiplos executados.
    entrada=[r for r in dados if r['processo'] in escolhidos]
    if not entrada:raise ValueError('Selecione pelo menos um processo.')
    grupos=defaultdict(set)
    for r in entrada:grupos[r['processo']].add(r['documento'])
    if consulta_nome:
        for processo in grupos:
            nomes={r['nome_esperado'] for r in entrada if r['processo']==processo}
            if len(nomes)>1:raise ValueError('Há nomes diferentes para o mesmo processo: '+processo)
    multiplos={p:len(docs) for p,docs in grupos.items() if len(docs)>1}
    aptos=[r for r in entrada if r['apto_consulta'] and r['processo'] not in multiplos]
    inaptos=[r for r in entrada if not r['apto_consulta']]
    extras={p:['MULTIPLOS_EXECUTADOS','',str(n),''] for p,n in multiplos.items()}
    def registrar_log(texto):
        evento('log',texto);evento('fase',texto)
    registrar_log('Motor de relacionamento 1.3.99 | Certidões: número do processo.pdf | '+str(Path(__file__).resolve()))
    armazenamento=Armazenamento(dados,entrada,extras,evento,registrar_log,preservar_resultados_anteriores=bool(historicos),
                               desconsiderar_anteriores=ignorar_historico_processos,retomar=bool(retomar_pasta))
    def conferir_nome(processo,documento):
        from relacionamento_bancario.nomes import conferir
        linhas=armazenamento.indice[processo]
        try:
            encontrado,status=conferir(page,documento,linhas[0]['nome_esperado'])
        except Exception as exc:
            for r in linhas:r.update(resultado_nome='CONFERÊNCIA NÃO REALIZADA',nome_encontrado='',erro_nome=str(exc))
            if not consulta_relacionamento:raise ValueError('CONFERÊNCIA NÃO REALIZADA | '+str(exc)) from exc
            registrar_log(processo+' | Conferência não realizada: '+str(exc));return
        for r in linhas:
            r.update(nome_encontrado=encontrado,resultado_nome=status)
        registrar_log(processo+' | '+status+' | '+encontrado)
    with tempfile.TemporaryDirectory(prefix='relacionamento_') as tmp:
        for r in inaptos:registrar_log('Linha '+str(r['linha'])+' | '+r['processo']+' | '+r['detalhe'])
        origem=Path(tmp)/'entrada.csv';escrever_csv_core(origem,aptos)
        filtrados=[]
        for n,arquivo in enumerate(historicos):
            if Path(arquivo).suffix.lower()=='.jsonl':
                _,salvos=ler_registro(arquivo)
                campos=['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO']
                linhas=[dict(zip(campos,[p,*r['valores'],r['documento']])) for p,r in salvos.items()]
            else:
                # Prefere o registro individual quando o CSV é um checkpoint antigo.
                individual=Path(arquivo).with_name('REGISTRO_RELACIONAMENTO.jsonl')
                if Path(arquivo).name.upper() in ('RESULTADO_GERAL.CSV','RESULTADO_GERAL.XLSX','RESULTADO_TOTAL.XLSX') and individual.is_file():
                    _,salvos=ler_registro(individual)
                    campos=['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO']
                    linhas=[dict(zip(campos,[p,*r['valores'],r['documento']])) for p,r in salvos.items()]
                else:
                    campos,linhas=core.ler_relatorio(arquivo)
            status=next((c for c in campos or [] if c.lower()=='status'),None)
            if not status:filtrados.append(arquivo);continue
            historico=Path(tmp)/('historico_'+str(n)+'.csv')
            with historico.open('w',encoding='utf-8-sig',newline='') as f:
                escritor=csv.DictWriter(f,fieldnames=campos,delimiter=';');escritor.writeheader()
                processo_col=next((c for c in campos if c.lower()=='processo'),None)
                ignorados={core.formatar_cnj(p) for p in ignorar_historico_processos}
                escritor.writerows(r for r in linhas if r[status] in ('COM RELACIONAMENTO','SEM RELACIONAMENTO','COM_RELACIONAMENTOS','CERTIDAO_SALVA','NOME VALIDADO','NOME DIVERGENTE') and (not ignorados or core.formatar_cnj(r.get(processo_col)) not in ignorados))
            filtrados.append(historico)
        retorno=core.executar_consultas(page,origem,pasta_base,historicos=filtrados,
            cancelar=cancelar,log=registrar_log,progresso=lambda d:evento('progresso',d),armazenamento=armazenamento,pasta_execucao=retomar_pasta,conferir_nome=conferir_nome if consulta_nome else None,somente_nome=not consulta_relacionamento)
    retorno.update(total=len({r['processo'] for r in entrada}),nao_aptos=len(inaptos))
    if retorno['motivo']=='CONCLUIDO' and (inaptos or extras):retorno['motivo']='CONCLUIDO COM PENDENCIAS'
    if retorno.get('relatorio_pendente'):
        retorno['motivo']+=' | Relatório pendente de atualização; registro individual preservado'
    retorno['resultado_excel']=Path(retorno['pasta'])/'RESULTADO_TOTAL.xlsx'
    return retorno


def executar_sessao(endereco,identificador,registros,pasta_base,**kwargs):
    from playwright.sync_api import sync_playwright
    endereco=verificar_conexao(endereco)
    with sync_playwright() as p:
        browser=p.chromium.connect_over_cdp(endereco,timeout=15000)
        page=escolher_pagina(browser,identificador)
        if kwargs.get('retomar_pasta'):
            from urllib.parse import urlsplit
            u=urlsplit(page.url)
            if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br' or not u.path.startswith('/minuta'):raise RuntimeError('A aba saiu da rotina de consulta; confira antes de retomar.')
            if u.path.startswith('/minuta/cadastrar'):page.goto(core.URL+'minuta',wait_until='domcontentloaded',timeout=30000)
        preparar_pagina(page)
        return executar_com_pagina(page,registros,pasta_base,**kwargs)
