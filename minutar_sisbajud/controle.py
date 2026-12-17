"""Contexto por execução e diário atômico; nenhuma credencial é persistida."""
from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path
import hashlib,json,os
from datetime import datetime
class Interrompido(Exception):pass
class Valor:
    def __init__(self,v):self.valor=v
    def get(self):return self.valor
    def set(self,v):self.valor=v
_CTX=ContextVar('minutar_execucao',default=None)
def contexto():
    c=_CTX.get()
    if c is None:raise RuntimeError('Execução de Minutar não inicializada.')
    return c
def verificar():
    c=_CTX.get()
    if c is not None and c.cancelar():raise Interrompido('Pausa ou parada solicitada.')
def marcar(estado,page=None,**extras):
    c=contexto();url=str(page.url) if page is not None else ''
    if url:
        from urllib.parse import urlsplit,urlunsplit
        u=urlsplit(url)
        if u.username or u.password:raise ValueError('Endereço de ordem inválido.')
        url=urlunsplit((u.scheme,u.netloc,u.path,'',''))
    if estado=='PROTOCOLO_CONFIRMADO':
        anterior=c.diario.obter(c.registro)
        data=anterior.get('data_protocolo') or c.registro.get('data_protocolo')
        if not data and anterior.get('estado') in ('PROTOCOLO_CONFIRMADO','CONCLUIDO'):
            data=anterior.get('data_hora') or c.registro.get('data_hora') or anterior.get('data')
        data=data or datetime.now().isoformat(timespec='seconds')
        c.registro['data_protocolo']=data;extras['data_protocolo']=data
    c.diario.gravar(c.registro,estado,url=url,**extras)
@contextmanager
def executar_contexto(c):
    t=_CTX.set(c)
    try:yield c
    finally:_CTX.reset(t)
def assinatura(r):
    return hashlib.sha256(json.dumps(list(r['values']),ensure_ascii=False,default=str).encode()).hexdigest()
class Diario:
    """Um evento durável por etapa; não regrava o lote inteiro a cada processo."""
    def __init__(self,pasta):
        self.path=Path(pasta)/'HISTORICO_MINUTAR.jsonl';self.dados={};self.seq=0
        if not self.path.exists():
            with self.path.open('xb') as f:
                f.write(b'{"schema":1,"tipo":"minutar"}\n');f.flush();os.fsync(f.fileno())
        with self.path.open('rb') as f:
            linha=f.readline()
            if not linha.endswith(b'\n') or json.loads(linha)!=dict(schema=1,tipo='minutar'):raise ValueError('Histórico de Minutar inválido; arquivo preservado.')
            self.posicao=f.tell()
            for linha in f:
                if not linha.endswith(b'\n'):break
                j=json.loads(linha)
                if j.get('seq')!=self.seq+1 or not isinstance(j.get('registro'),dict):raise ValueError('Sequência do histórico inválida; arquivo preservado.')
                self.dados[j['processo']]=j['registro'];self.seq=j['seq'];self.posicao=f.tell()
    def obter(self,r):
        from .planilha import digits
        d=self.dados.get(digits(r['values'][1]),{})
        if d and d.get('assinatura')!=assinatura(r):raise ValueError('Dados do processo diferem do histórico. Confira antes de repetir.')
        return dict(d)
    def gravar(self,r,estado,**extras):
        from .planilha import digits
        p=digits(r['values'][1]);d=self.obter(r);d.update(assinatura=assinatura(r),estado=estado,data=datetime.now().isoformat(timespec='seconds'),**extras)
        evento=dict(seq=self.seq+1,processo=p,registro=d)
        raw=(json.dumps(evento,ensure_ascii=False,separators=(',',':'))+'\n').encode()
        with self.path.open('r+b') as f:
            f.seek(self.posicao);f.truncate();f.write(raw);f.flush();os.fsync(f.fileno());self.posicao=f.tell()
        self.seq+=1;self.dados[p]=d

@contextmanager
def trava_execucao(pasta):
    """Trava do sistema operacional: liberada inclusive se o processo cair."""
    f=(Path(pasta)/'.MINUTAR_EM_EXECUCAO.lock').open('a+b')
    bloqueado=False
    try:
        if f.seek(0,2)==0:f.write(b'0');f.flush()
        f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            bloqueado=True
        except OSError as exc:raise RuntimeError('Outra execução de Minutar está usando esta pasta. Aguarde antes de retomar.') from exc
        yield
    finally:
        if bloqueado:
            if os.name=='nt':
                import msvcrt
                f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_UN)
        f.close()
