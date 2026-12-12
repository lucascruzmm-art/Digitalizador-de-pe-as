"""Orquestra Excel + motor recebido na mesma thread do Playwright."""
import copy,csv
from collections import defaultdict
import tempfile
from pathlib import Path
if __package__:
    from . import sisbajud_core as core
    from .planilhas import escrever_csv_core,exportar_excel,aplicar_snapshot,revalidar
    from .navegador import verificar_conexao,escolher_pagina,preparar_pagina
else:
    import sisbajud_core as core
    from planilhas import escrever_csv_core,exportar_excel,aplicar_snapshot,revalidar
    from navegador import verificar_conexao,escolher_pagina,preparar_pagina


def executar_com_pagina(page,registros,pasta_base,*,processos=None,historicos=(),cancelar=lambda:False,evento=lambda tipo,dados:None):
    dados=copy.deepcopy(registros)
    for registro in dados:revalidar(registro)
    escolhidos=set(processos) if processos is not None else {r['processo'] for r in dados}
    # Uma seleção inclui todas as linhas do processo: não contornar a regra de múltiplos executados.
    entrada=[r for r in dados if r['processo'] in escolhidos]
    if not entrada:raise ValueError('Selecione pelo menos um processo.')
    grupos=defaultdict(set)
    for r in entrada:grupos[r['processo']].add(r['documento'])
    multiplos={p:len(docs) for p,docs in grupos.items() if len(docs)>1}
    aptos=[r for r in entrada if r['apto_consulta'] and r['processo'] not in multiplos]
    inaptos=[r for r in entrada if not r['apto_consulta']]
    extras={p:['MULTIPLOS_EXECUTADOS','',str(n),''] for p,n in multiplos.items()}
    pastas_vistas=set()
    def salvar(pasta,resultados):
        pasta=Path(pasta)
        if pasta not in pastas_vistas:
            pastas_vistas.add(pasta);evento('pasta',str(pasta.resolve()))
            exportar_excel(pasta/'ENTRADA_CONSULTADA.xlsx',entrada)
        consolidado=dict(resultados,**extras)
        aplicar_snapshot(dados,consolidado)
        docs={r['processo']:r['documento'] for r in entrada}
        core._csv_atomico(pasta/'RESULTADO_GERAL.csv',['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO'],
            [[c,*valores,docs.get(c,'')] for c,valores in consolidado.items()]+[[r['processo'],r['resultado'],'',r['detalhe'],r['data_hora'],r['documento_original']] for r in inaptos])
        exportar_excel(pasta/'RESULTADO.xlsx',dados)
        evento('linhas',copy.deepcopy(dados))
    def registrar_log(texto):
        evento('log',texto);evento('fase',texto)
    with tempfile.TemporaryDirectory(prefix='relacionamento_') as tmp:
        for r in inaptos:registrar_log('Linha '+str(r['linha'])+' | '+r['processo']+' | '+r['detalhe'])
        origem=Path(tmp)/'entrada.csv';escrever_csv_core(origem,aptos)
        filtrados=[]
        for n,arquivo in enumerate(historicos):
            with Path(arquivo).open(encoding='utf-8-sig',newline='') as f:
                leitor=csv.DictReader(f,delimiter=';');campos=leitor.fieldnames;linhas=list(leitor)
            status=next((c for c in campos or [] if c.lower()=='status'),None)
            if not status:filtrados.append(arquivo);continue
            historico=Path(tmp)/('historico_'+str(n)+'.csv')
            with historico.open('w',encoding='utf-8-sig',newline='') as f:
                escritor=csv.DictWriter(f,fieldnames=campos,delimiter=';');escritor.writeheader()
                escritor.writerows(r for r in linhas if r[status] in ('COM RELACIONAMENTO','SEM RELACIONAMENTO','COM_RELACIONAMENTOS','CERTIDAO_SALVA'))
            filtrados.append(historico)
        retorno=core.executar_consultas(page,origem,pasta_base,historicos=filtrados,
            cancelar=cancelar,log=registrar_log,progresso=lambda d:evento('progresso',d),ao_salvar=salvar)
    retorno.update(total=len({r['processo'] for r in entrada}),nao_aptos=len(inaptos))
    if retorno['motivo']=='CONCLUIDO' and (inaptos or extras):retorno['motivo']='CONCLUIDO COM PENDENCIAS'
    retorno['resultado_excel']=Path(retorno['pasta'])/'RESULTADO.xlsx'
    return retorno


def executar_sessao(endereco,identificador,registros,pasta_base,**kwargs):
    from playwright.sync_api import sync_playwright
    endereco=verificar_conexao(endereco)
    with sync_playwright() as p:
        browser=p.chromium.connect_over_cdp(endereco,timeout=15000)
        page=escolher_pagina(browser,identificador)
        preparar_pagina(page)
        return executar_com_pagina(page,registros,pasta_base,**kwargs)
