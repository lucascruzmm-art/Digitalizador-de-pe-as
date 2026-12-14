"""Conexão local ao navegador. Nunca fecha o navegador nem acessa senhas."""
import json
import os
import shutil
import socket
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler

URL_ORDENS='https://sisbajud.cnj.jus.br/ordem-judicial'
PORTA=9223

def endereco_local(endereco):
    u=urlsplit(endereco)
    if (u.scheme!='http' or u.hostname not in ('localhost','127.0.0.1','::1') or u.username or u.password or u.query or u.fragment or u.path not in ('','/')):
        raise ValueError('A conexão deve ser local, por exemplo http://127.0.0.1:9223.')
    if not u.port or not 1<=u.port<=65535:raise ValueError('Porta local inválida.')
    return endereco.rstrip('/')

def verificar_conexao(endereco):
    endereco=endereco_local(endereco)
    try:
        with build_opener(ProxyHandler({})).open(endereco+'/json/version',timeout=3) as resposta:info=json.load(resposta)
    except Exception as exc:raise RuntimeError('Navegador não conectado. Use Abrir navegador, entre no Sisbajud e tente novamente.') from exc
    ws=urlsplit(info.get('webSocketDebuggerUrl',''))
    if ws.scheme not in ('ws','wss') or ws.hostname not in ('localhost','127.0.0.1','::1'):
        raise RuntimeError('A conexão retornada pelo navegador não é local.')
    return endereco

def localizar_executavel():
    candidatos=[]
    for variavel in ('PROGRAMFILES(X86)','PROGRAMFILES','LOCALAPPDATA'):
        base=os.environ.get(variavel)
        if base:
            candidatos.extend([Path(base)/'Microsoft/Edge/Application/msedge.exe',Path(base)/'Google/Chrome/Application/chrome.exe'])
    for nome in ('msedge','msedge.exe','google-chrome','chromium','chrome.exe'):
        p=shutil.which(nome)
        if p:candidatos.append(Path(p))
    for p in candidatos:
        if p.is_file():return p
    raise RuntimeError('Edge ou Chrome não encontrado. Instale um deles para abrir o navegador de consulta.')

def abrir_navegador(endereco,perfil):
    endereco=endereco_local(endereco);u=urlsplit(endereco)
    try:
        verificar_conexao(endereco)
        return 'Navegador já aberto. Entre em Ordens Judiciais e use Verificar navegador.'
    except RuntimeError:pass
    try:
        with socket.create_connection((u.hostname,u.port),timeout=.5):
            raise RuntimeError('A porta escolhida já está em uso por outro serviço. Altere a porta em Conexão.')
    except (ConnectionRefusedError,TimeoutError,OSError):pass
    exe=localizar_executavel();perfil=Path(perfil).resolve();perfil.mkdir(parents=True,exist_ok=True)
    subprocess.Popen([str(exe),f'--remote-debugging-port={u.port}','--remote-debugging-address=127.0.0.1',
        '--user-data-dir='+str(perfil),'--no-first-run','--disable-popup-blocking','--new-window',URL_ORDENS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return 'Navegador aberto. Faça o login e deixe Ordens Judiciais aberta; depois use Verificar navegador.'

def pagina_sisbajud(url):
    u=urlsplit(url)
    return u.scheme=='https' and u.hostname=='sisbajud.cnj.jus.br' and (u.path.rstrip('/')=='/ordem-judicial' or u.path.startswith('/ordem-judicial/'))

def paginas_disponiveis(browser):
    saida=[]
    for contexto in browser.contexts:
        for page in contexto.pages:
            if not pagina_sisbajud(page.url):continue
            sessao=contexto.new_cdp_session(page)
            try:ident=sessao.send('Target.getTargetInfo')['targetInfo']['targetId']
            finally:sessao.detach()
            saida.append((ident,page))
    return saida

def listar_abas(endereco):
    from playwright.sync_api import sync_playwright
    endereco=verificar_conexao(endereco)
    with sync_playwright() as p:
        browser=p.chromium.connect_over_cdp(endereco,timeout=15000)
        return [dict(id=ident,titulo=page.title(),url=page.url) for ident,page in paginas_disponiveis(browser)]
    # Sair do Playwright desconecta o driver; não chamar browser.close().

def escolher_pagina(browser,identificador=''):
    paginas=paginas_disponiveis(browser)
    if identificador:
        alvos=[page for ident,page in paginas if ident==identificador]
        if len(alvos)!=1:raise RuntimeError('A aba escolhida foi fechada ou mudou. Use Verificar navegador novamente.')
        return alvos[0]
    if len(paginas)!=1:raise RuntimeError('Deixe somente uma aba do Sisbajud aberta nesse navegador e verifique a conexão.')
    return paginas[0][1]

def preparar_pagina(page):
    if not pagina_sisbajud(page.url):raise RuntimeError('Abra a consulta de Ordens Judiciais do Sisbajud e verifique o navegador novamente.')
    page.bring_to_front()
