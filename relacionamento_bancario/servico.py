"""Orquestra Excel + motor recebido na mesma thread do Playwright."""
import copy
import tempfile
from pathlib import Path
if __package__:
    from . import sisbajud_core as core
    from .planilhas import escrever_csv_core,exportar_excel,aplicar_snapshot
    from .navegador import verificar_conexao,escolher_pagina,preparar_pagina
else:
    import sisbajud_core as core
    from planilhas import escrever_csv_core,exportar_excel,aplicar_snapshot
    from navegador import verificar_conexao,escolher_pagina,preparar_pagina


def executar_com_pagina(page,registros,pasta_base,*,processos=None,historicos=(),cancelar=lambda:False,evento=lambda tipo,dados:None):
    dados=copy.deepcopy(registros)
    escolhidos=set(processos) if processos is not None else {r['processo'] for r in dados}
    # Uma seleção inclui todas as linhas do processo: não contornar a regra de múltiplos executados.
    entrada=[r for r in dados if r['processo'] in escolhidos]
    if not entrada:raise ValueError('Selecione pelo menos um processo.')
    pastas_vistas=set()
    def salvar(pasta,resultados):
        pasta=Path(pasta)
        if pasta not in pastas_vistas:
            pastas_vistas.add(pasta);evento('pasta',str(pasta.resolve()))
            exportar_excel(pasta/'ENTRADA_CONSULTADA.xlsx',entrada)
        aplicar_snapshot(dados,resultados)
        exportar_excel(pasta/'RESULTADO.xlsx',dados)
        evento('linhas',copy.deepcopy(dados))
    def registrar_log(texto):
        evento('log',texto);evento('fase',texto)
    with tempfile.TemporaryDirectory(prefix='relacionamento_') as tmp:
        origem=Path(tmp)/'entrada.csv';escrever_csv_core(origem,entrada)
        retorno=core.executar_consultas(page,origem,pasta_base,historicos=historicos,
            cancelar=cancelar,log=registrar_log,progresso=lambda d:evento('progresso',d),ao_salvar=salvar)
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
