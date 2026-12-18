"""Alternativas Salvar/Fechar, somente no formulário SAJ confirmado."""
import unicodedata
class BotaoDesabilitado(RuntimeError):pass
class CliqueNaoEnviado(RuntimeError):pass
class EnvioIncerto(RuntimeError):pass

def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFD',str(texto)) if not unicodedata.combining(c)).replace('&','').upper().strip()

def conferir(motor,janela,pid=None,ancora=None):
    import win32gui as w
    import win32process as p
    motor.verificar()
    if not janela or not w.IsWindow(janela):raise RuntimeError('Formulário do SAJ não confirmado; atalho não enviado.')
    ativo=w.GetForegroundWindow();raiz=w.GetAncestor(janela,2) or janela
    processo=p.GetWindowThreadProcessId(janela)[1]
    if (not ativo or not w.IsWindowVisible(janela) or not w.IsWindowEnabled(janela)
        or not w.IsWindowEnabled(raiz) or (w.GetAncestor(ativo,2) or ativo)!=raiz
        or p.GetWindowThreadProcessId(ativo)[1]!=processo or pid is not None and processo!=pid):
        raise RuntimeError('Outra janela está ativa ou o formulário está bloqueado; atalho não enviado.')
    titulo=normalizar(w.GetWindowText(janela))
    if janela==raiz and ('SISTEMA DE AUTOMACAO DA JUSTICA' in titulo or titulo.startswith('SAJPG')) and ancora is None:
        raise RuntimeError('A moldura principal do SAJ não é o formulário a salvar/fechar.')
    if ancora is not None:
        ponto=(int(ancora.left+ancora.width//2),int(ancora.top+ancora.height//2));sobre=w.WindowFromPoint(ponto)
        if not sobre or (w.GetAncestor(sobre,2) or sobre)!=raiz or p.GetWindowThreadProcessId(sobre)[1]!=processo:
            raise RuntimeError('Título do formulário encoberto; atalho não enviado.')
    pai=w.GetParent(janela)
    if pai and 'MDICLIENT' in w.GetClassName(pai).upper():
        atual=w.SendMessage(pai,0x0229,0,0)
        if atual!=janela:
            w.SendMessage(pai,0x0222,janela,0)
            if w.SendMessage(pai,0x0229,0,0)!=janela:raise RuntimeError('A página do SAJ não ficou ativa.')
    return janela

def botao_nativo(motor,janela,nome):
    import win32gui as w
    from types import SimpleNamespace
    alvos=[]
    def filho(h,_):
        if w.IsWindowVisible(h) and normalizar(w.GetWindowText(h))==normalizar(nome) and w.GetClassName(h).upper().endswith(('BUTTON','BITBTN')):alvos.append(h)
    w.EnumChildWindows(janela,filho,None)
    if len(alvos)!=1:return None
    h=alvos[0]
    if not w.IsWindowEnabled(h):raise BotaoDesabilitado(nome+' está desabilitado; não enviar atalho.')
    e,t,d,b=w.GetWindowRect(h)
    return SimpleNamespace(left=e,top=t,width=d-e,height=b-t)

def interrupcao(motor,exc):
    nomes={type(exc).__name__};base=getattr(motor.pg,'FailSafeException',None)
    return bool(base is not None and isinstance(base,type) and isinstance(exc,base)) or bool(nomes&{'ParadaSolicitada','FailSafeException','FalhaEtapa'})

def enviar(motor,nome,janela,*,pid=None,ancora=None,antes=None):
    chave={'salvar':'s','fechar':'f','limpar':'l'}[nome.lower()]
    conferir(motor,janela,pid,ancora)
    # Botão nativo desabilitado não deve ser contornado por teclado.
    import win32gui as w
    if janela!=(w.GetAncestor(janela,2) or janela) or ancora is None:botao_nativo(motor,janela,nome)
    if ancora is not None and ('SISTEMA DE AUTOMACAO DA JUSTICA' in normalizar(w.GetWindowText(janela)) or normalizar(w.GetWindowText(janela)).startswith('SAJPG')):
        motor.pg.click(int(ancora.left+ancora.width//2),int(ancora.top+ancora.height//2))
        motor.aguardar(.1)
    motor.verificar();conferir(motor,janela,pid,ancora)
    if antes:antes('atalho')
    motor.log(nome+': botão não localizado ou clique não realizado; enviar Alt+'+chave.upper()+' no formulário conferido.')
    motor.pg.hotkey('alt',chave)
    return 'atalho'

def acionar(motor,nome,janela,localizar,*,pid=None,ancora=None,validar_clique=None,pausa=.5,antes=None):
    conferir(motor,janela,pid,ancora)
    try:
        caixa=localizar()
        if caixa is None:raise CliqueNaoEnviado('Botão ausente.')
        if validar_clique is not None and validar_clique(caixa) is False:raise CliqueNaoEnviado('Botão encoberto ou não clicável.')
        ponto=(int(caixa.left+caixa.width//2),int(caixa.top+caixa.height//2))
    except Exception as exc:
        if interrupcao(motor,exc) or isinstance(exc,BotaoDesabilitado):raise
        via=enviar(motor,nome,janela,pid=pid,ancora=ancora,antes=antes)
    else:
        conferir(motor,janela,pid,ancora)
        if antes:antes('clique')
        try:
            retorno=motor.pg.click(*ponto)
        except Exception as exc:
            if interrupcao(motor,exc):raise
            if isinstance(exc,CliqueNaoEnviado):
                via=enviar(motor,nome,janela,pid=pid,ancora=ancora,antes=antes)
            else:
                raise EnvioIncerto(nome+': clique iniciado sem confirmação; não reenviar o comando automaticamente.') from exc
        else:
            via=enviar(motor,nome,janela,pid=pid,ancora=ancora,antes=antes) if retorno is False else 'clique'
    # Falha na espera posterior nunca provoca um segundo Salvar/Fechar.
    motor.aguardar(pausa)
    return via
