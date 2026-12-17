"""A mesma aba é preservada quando passa de minuta para ordem protocolada."""
import re
from urllib.parse import urlsplit
from relacionamento_bancario.navegador import abrir_navegador,verificar_conexao

def pagina_minutar(url):
    u=urlsplit(url)
    return (u.scheme=='https' and u.hostname=='sisbajud.cnj.jus.br' and not u.username and not u.password
            and u.port in (None,443) and re.fullmatch(r'/(?:minuta|ordem-judicial)(?:/[^/?#]+){0,3}/?',u.path) is not None
            and not u.path.lower().endswith('.pdf'))
def paginas_disponiveis(browser):
    saida=[]
    for contexto in browser.contexts:
        for page in contexto.pages:
            if page.is_closed() or not pagina_minutar(page.url):continue
            sessao=contexto.new_cdp_session(page)
            try:ident=sessao.send('Target.getTargetInfo')['targetInfo']['targetId']
            finally:sessao.detach()
            saida.append((ident,page))
    return saida
def escolher_pagina(browser,identificador=''):
    paginas=paginas_disponiveis(browser)
    alvos=[p for ident,p in paginas if ident==identificador] if identificador else [p for _,p in paginas]
    if len(alvos)!=1:raise RuntimeError('A aba de Minutar não foi identificada unicamente. Use Verificar conexão e selecione a aba correta.')
    return alvos[0]
def listar_abas(endereco):
    from playwright.sync_api import sync_playwright
    endereco=verificar_conexao(endereco)
    with sync_playwright() as p:
        browser=p.chromium.connect_over_cdp(endereco,timeout=15000)
        return [dict(id=ident,titulo=page.title(),url=page.url) for ident,page in paginas_disponiveis(browser)]
