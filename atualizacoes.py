"""Releases estáveis com instalador e SHA-256 fornecido pelo GitHub."""
import urllib.error
import socket,ssl,webbrowser
import json,threading,urllib.request,re,queue,hashlib,os,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from janela_atualizacao import JanelaDownload
class DownloadCancelado(Exception):pass
URL='https://api.github.com/repos/lucascruzmm-art/Robo-Sisbajud/releases/latest'
PREFIXO='https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/download/'
PAGINA='https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/latest'
MANIFESTO=PAGINA+'/download/atualizacao.json'
def versao(s):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',s)
    return tuple(map(int,m.groups())) if m else None
def selecionar(j,atual):
    nova=versao(j.get('tag_name',''));local=versao(atual)
    if not nova or not local or nova<=local or j.get('draft') or j.get('prerelease'):return None
    for a in j.get('assets',[]):
        u=a.get('browser_download_url','');d=a.get('digest','') or ''
        if re.fullmatch(r'Instalar_Robo_Sisbajud_[0-9.]+\.exe',a.get('name','')) and u.startswith(PREFIXO) and re.fullmatch(r'sha256:[0-9a-f]{64}',d) and 0<a.get('size',0)<=1024**3:
            return dict(versao=j['tag_name'],url=u,sha256=d[7:],size=a['size'])
    return None
def motivo_consulta(exc):
    if isinstance(exc,urllib.error.HTTPError):
        if exc.code in (403,429):return 'acesso limitado ou bloqueado (HTTP '+str(exc.code)+')'
        return 'resposta HTTP '+str(exc.code)
    causa=getattr(exc,'reason',exc)
    if isinstance(causa,(TimeoutError,socket.timeout)):return 'tempo de conexão esgotado'
    if isinstance(causa,ssl.SSLError):return 'falha na verificação do certificado HTTPS'
    if isinstance(exc,(ValueError,TypeError,KeyError)):return 'resposta de atualização inválida'
    return 'falha de conexão; confira a rede ou o proxy'
def consultar(atual):
    erros=[]
    # O arquivo público de cada release evita depender do limite da API.
    for nome,url in (('Site do GitHub',MANIFESTO),('API do GitHub',URL)):
        req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'Robo-Sisbajud','Cache-Control':'no-cache'})
        try:
            with urllib.request.urlopen(req,timeout=10) as r:
                if url==MANIFESTO and (urlsplit(r.geturl()).hostname or '') not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
                    raise ValueError('Servidor de atualização inválido.')
                dados=r.read(1024*1024+1)
                if len(dados)>1024*1024:raise ValueError('Resposta grande demais.')
                j=json.loads(dados)
                if not isinstance(j,dict) or not versao(j.get('tag_name','')):raise ValueError('Versão inválida.')
                info=selecionar(j,atual)
                if versao(j['tag_name'])>versao(atual) and not info and not (j.get('draft') or j.get('prerelease')):
                    raise ValueError('Instalador sem integridade confirmada.')
                return info
        except (OSError,ValueError,TypeError,KeyError) as exc:
            erros.append(nome+': '+motivo_consulta(exc))
    raise RuntimeError('Não foi possível consultar as duas fontes.\n'+'\n'.join(erros))
def baixar(info,pasta,progresso=lambda n,t:None,cancelar=lambda:False):
    if not versao(info['versao']) or not info['url'].startswith(PREFIXO):raise ValueError('Origem do instalador inválida.')
    pasta=Path(pasta);pasta.mkdir(parents=True,exist_ok=True);destino=pasta/('Instalar_Robo_Sisbajud_'+info['versao'].lstrip('v')+'.exe');tmp=destino.with_suffix('.parcial')
    try:
        if cancelar():raise DownloadCancelado('Download cancelado.')
        if destino.exists() and destino.stat().st_size==info['size'] and hashlib.sha256(destino.read_bytes()).hexdigest()==info['sha256']:
            if cancelar():raise DownloadCancelado('Download cancelado.')
            progresso(info['size'],info['size']);return destino
        h=hashlib.sha256();n=0
        with urllib.request.urlopen(info['url'],timeout=20) as r,tmp.open('wb') as f:
            host=urlsplit(r.geturl()).hostname or ''
            if host not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):raise ValueError('Servidor de download não reconhecido.')
            while True:
                if cancelar():raise DownloadCancelado('Download cancelado.')
                bloco=r.read(256*1024)
                if cancelar():raise DownloadCancelado('Download cancelado.')
                if not bloco:break
                n+=len(bloco)
                if n>info['size']:raise ValueError('Tamanho do instalador inesperado.')
                f.write(bloco);h.update(bloco);progresso(n,info['size'])
            f.flush();os.fsync(f.fileno())
        if n!=info['size'] or h.hexdigest()!=info['sha256']:raise ValueError('Integridade do instalador não confirmada.')
        if cancelar():raise DownloadCancelado('Download cancelado.')
        os.replace(tmp,destino);return destino
    finally:tmp.unlink(missing_ok=True)
def ocupado(app):
    return app.executando or any(getattr(app,n,False) for n in ('rel_operando','des_operando','min_operando'))
def iniciar(app,atual,manual=False):
    janela=getattr(app,'_atualizacao_janela',None)
    if janela is not None and not ocupado(app) and (getattr(app,'_atualizacao_baixando',False) or janela.pronto):
        janela.mostrar();return
    if getattr(app,'_atualizacao_consultando',False) or getattr(app,'_atualizacao_baixando',False):return
    app._atualizacao_consultando=True;fila=queue.SimpleQueue()
    def download(info):
        app._atualizacao_baixando=True
        app.fechar_aviso_controle();q=queue.SimpleQueue();cancelamento=threading.Event()
        def instalar(p):
            if ocupado(app):return
            app.fechar_aviso_controle()
            try:subprocess.Popen([str(p)],cwd=str(p.parent))
            except OSError as exc:
                app.mostrar_aviso('Instalador não iniciado',f'Não foi possível abrir o instalador: {exc}',[('Tentar novamente',lambda:instalar(p)),('Fechar',app.fechar_aviso_controle)]);return
            app.root.destroy()
        janela=JanelaDownload(app,info,cancelamento.set,instalar);app._atualizacao_janela=janela
        def worker_download():
            try:
                p=baixar(info,Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'RoboSisbajud'/'Atualizacoes',lambda n,t:q.put(('progresso',(n,t))),cancelar=cancelamento.is_set)
                q.put(('pronto',p))
            except DownloadCancelado:q.put(('cancelado',None))
            except Exception as exc:q.put(('erro',str(exc)))
        def poll_download():
            if ocupado(app) or getattr(app,'_controle_dialogo',None) is not None:
                janela.ocultar();app.root.after(1000,poll_download);return
            pronto=None;progresso=None
            try:
                while True:
                    tipo,v=q.get_nowait()
                    if tipo=='progresso':progresso=v
                    elif tipo=='pronto':pronto=v
                    else:
                        app._atualizacao_baixando=False;janela.fechar();app._atualizacao_janela=None
                        if tipo=='erro':app.mostrar_aviso('Atualização não baixada',v,[('Fechar',app.fechar_aviso_controle)])
                        return
            except queue.Empty:pass
            if progresso:janela.atualizar(*progresso)
            if pronto:
                app._atualizacao_baixando=False
                if cancelamento.is_set():janela.fechar();app._atualizacao_janela=None
                else:janela.concluido(pronto)
                return
            app.root.after(150,poll_download)
        threading.Thread(target=worker_download,daemon=True).start();app.root.after(150,poll_download)
    def worker():
        try:fila.put(('ok',consultar(atual)))
        except Exception as exc:fila.put(('erro',str(exc)))
    def poll():
        if ocupado(app) or getattr(app,'_controle_dialogo',None) is not None:app.root.after(1000,poll);return
        try:tipo,info=fila.get_nowait()
        except queue.Empty:app.root.after(200,poll);return
        app._atualizacao_consultando=False
        if tipo=='ok' and info:app.mostrar_aviso('Nova versão disponível',f'A versão {info["versao"]} está disponível.\nSua versão: {atual}',[('Baixar atualização',lambda:download(info)),('Lembrar depois',app.fechar_aviso_controle)])
        elif manual:app.mostrar_aviso('Atualizações','Nenhuma atualização estável disponível.' if tipo=='ok' else str(info)+'\nVocê pode baixar o instalador pela página de versões.',([('Fechar',app.fechar_aviso_controle)] if tipo=='ok' else [('Abrir página de download',lambda:webbrowser.open(PAGINA)),('Fechar',app.fechar_aviso_controle)]))
    threading.Thread(target=worker,daemon=True).start();app.root.after(200,poll)
