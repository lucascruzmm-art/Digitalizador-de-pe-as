"""Navegação de recuperação restrita a páginas e diálogos conhecidos do SAJ."""
import time

def normalizar(texto):
    import unicodedata
    return unicodedata.normalize('NFKD',str(texto)).encode('ascii','ignore').decode().upper().strip()

def conferir_pagina(motor, pagina):
    import win32gui as w
    import win32process as p
    if not pagina or not w.IsWindow(pagina):
        raise RuntimeError('A página de recuperação não existe mais.')
    ativo=w.GetForegroundWindow();raiz=w.GetAncestor(pagina,2) or pagina
    if (not ativo or not w.IsWindowVisible(pagina) or not w.IsWindowEnabled(pagina)
            or not w.IsWindowEnabled(raiz) or (w.GetAncestor(ativo,2) or ativo)!=raiz
            or p.GetWindowThreadProcessId(ativo)[1]!=p.GetWindowThreadProcessId(pagina)[1]):
        raise RuntimeError('A página do SAJ está bloqueada ou outra janela está ativa; atalho não enviado.')
    return raiz

def conferir_limpeza(motor,pagina,tela):
    """Alt+L só nas páginas de Processo, sem formulário/modal por cima."""
    if tela not in ('autos','digitalizacao') or getattr(motor,'tela_atual','')!=tela:
        raise RuntimeError('Limpeza exige a página de Processo reconhecida.')
    if tela=='autos' and (not getattr(motor,'autos_iniciados',False)
                         or pagina!=getattr(motor,'autos_hwnd',None)):
        raise RuntimeError('Página dos autos não confirmada para limpar.')
    conferir_pagina(motor,pagina)
    if motor.supervisor.leitor.ler() is not None:
        raise RuntimeError('Há um diálogo sobre a página; Limpar/Alt+L não enviado.')

def limpar_autos(motor):
    import win32gui as w
    pagina=getattr(motor,'autos_hwnd',None)
    if getattr(motor,'tela_atual','')!='autos' or not getattr(motor,'autos_iniciados',False):
        raise RuntimeError('Alt+L de limpeza exige a página de autos confirmada, fora da janela de liberação.')
    conferir_pagina(motor,pagina)
    # Um formulário de liberação ou outro modal exige tratamento próprio antes.
    if motor.supervisor.leitor.ler() is not None:
        raise RuntimeError('Há um diálogo sobre os autos; Alt+L de limpeza não enviado.')
    motor.ativar_autos()
    conferir_pagina(motor,pagina)
    if motor.supervisor.leitor.ler() is not None:
        raise RuntimeError('Uma janela apareceu antes de Alt+L; limpeza não enviada.')
    motor.log('Limpar não localizado: Alt+L nos autos confirmados; conferir campo Processo vazio.')
    motor.pg.hotkey('alt','l')

def fechar_pagina(motor,pagina):
    import win32gui as w
    raiz=conferir_pagina(motor,pagina)
    # Nunca Alt+F no programa principal: só uma página auxiliar conhecida.
    if pagina==raiz:
        raise RuntimeError('Fechar pela recuperação não pode encerrar a moldura principal do SAJ.')
    e,t,d,b=w.GetWindowRect(pagina);ponto=(int(e+min(180,(d-e)//2)),int(t+12))
    sobre=w.WindowFromPoint(ponto)
    if sobre!=pagina and not w.IsChild(pagina,sobre):
        raise RuntimeError('A página a fechar está encoberta; Alt+F não enviado.')
    pai=w.GetParent(pagina)
    if pai and 'MDICLIENT' in w.GetClassName(pai).upper():
        w.SendMessage(pai,0x0222,pagina,0)
    motor.pg.click(*ponto)
    motor.aguardar(.1)
    conferir_pagina(motor,pagina)
    motor.log('Fechar não localizado: Alt+F somente na página auxiliar conferida do SAJ.')
    motor.pg.hotkey('alt','f')
    limite=time.monotonic()+1.2
    while w.IsWindow(pagina) and w.IsWindowVisible(pagina):
        motor.verificar()
        if time.monotonic()>=limite:
            # X nativo somente da janela auxiliar, nunca da moldura principal.
            if w.GetParent(pagina)==pai and (w.GetAncestor(pagina,2) or pagina)==raiz:
                w.PostMessage(pagina,0x0010,0,0)
            break
        motor.aguardar(.1)
    limite=time.monotonic()+1
    while w.IsWindow(pagina) and w.IsWindowVisible(pagina):
        motor.verificar()
        if time.monotonic()>=limite:
            raise RuntimeError('A página auxiliar não fechou após Alt+F e X; navegação ainda bloqueada.')
        motor.aguardar(.1)
    return True

def dispensar_dialogo(motor,janela):
    """Cancela/fecha somente o modal ativo do próprio SAJ; não confirma gravações."""
    import win32gui as w
    import win32process as p
    import saj_continuidade as c
    if not janela or not janela.pertence_saj or not janela.modal:
        return False
    if c.classificar(janela) in ('sessao','conexao'):
        return False
    h=janela.hwnd
    if (w.GetForegroundWindow()!=h or not w.IsWindow(h)
            or p.GetWindowThreadProcessId(h)[1]!=janela.pid):
        return False
    consulta=getattr(getattr(motor,'observador',None),'janela_consulta',None)
    base=int(getattr(consulta,'handle',0) or 0)
    if h==getattr(motor,'autos_hwnd',None) or base and h==(w.GetAncestor(base,2) or base):
        return False
    botao=c.botao_dispensa(janela,c.classificar(janela))
    if botao:
        if not motor.supervisor.leitor.dispensar(janela,botao):
            if normalizar(botao.texto)!='FECHAR':return False
            import atalhos_saj
            atalhos_saj.enviar(motor,'Fechar',h,pid=janela.pid)
            via='Alt+F'
        else:via=botao.texto
    else:
        # Sem botão reconhecido: usuário autorizou Fechar/Alt+F/X do modal.
        motor.pg.hotkey('alt','f');via='Alt+F'
    limite=time.monotonic()+.8
    while w.IsWindow(h) and w.IsWindowVisible(h):
        motor.verificar()
        if time.monotonic()>=limite:
            if w.GetForegroundWindow()!=h or p.GetWindowThreadProcessId(h)[1]!=janela.pid:
                return False
            w.PostMessage(h,0x0010,0,0);via+=' e X'
            break
        motor.aguardar(.1)
    limite=time.monotonic()+.8
    while w.IsWindow(h) and w.IsWindowVisible(h):
        motor.verificar()
        if time.monotonic()>=limite:return False
        motor.aguardar(.1)
    motor.log('Janela auxiliar fechada na recuperação: '+janela.titulo+' | '+via)
    motor.supervisor.registrar(janela,'janela_fechada',via)
    return True

def reativar_saj(motor):
    consulta=getattr(getattr(motor,'observador',None),'janela_consulta',None)
    if not getattr(motor,'autos_hwnd',None) and not getattr(consulta,'handle',None):return False
    import win32gui as w
    import win32process as p
    base=getattr(motor,'autos_hwnd',None)
    if not base or not w.IsWindow(base):
        base=int(getattr(getattr(getattr(motor,'observador',None),'janela_consulta',None),'handle',0) or 0)
    if not base or not w.IsWindow(base):return False
    ativo=w.GetForegroundWindow();pid=p.GetWindowThreadProcessId(base)[1]
    if ativo and p.GetWindowThreadProcessId(ativo)[1]==pid:return True
    raiz=w.GetAncestor(base,2) or base
    if not w.IsWindowEnabled(raiz):return False
    try:w.SetForegroundWindow(raiz)
    except Exception:
        from pywinauto import Desktop
        Desktop(backend='win32').window(handle=raiz).set_focus()
    motor.aguardar(.15)
    ativo=w.GetForegroundWindow()
    if ativo and p.GetWindowThreadProcessId(ativo)[1]==pid:
        motor.log('Foco devolvido ao SAJ conhecido; nenhum outro programa foi fechado.')
        return True
    return False

def localizar_pagina(motor,titulo):
    import win32gui as w
    consulta=getattr(getattr(motor,'observador',None),'janela_consulta',None)
    base=int(getattr(consulta,'handle',0) or 0)
    if not base or not w.IsWindow(base):
        # A juntada pode iniciar sem jamais abrir o Fluxo/Pesquisar.
        import win32process as pr
        ativo=w.GetForegroundWindow()
        if not ativo or not w.IsWindow(ativo):return None
        raiz=w.GetAncestor(ativo,2) or ativo
        nome=normalizar(w.GetWindowText(raiz))
        esperado=getattr(getattr(motor,'observador',None),'pid_saj',None)
        if not ('SISTEMA DE AUTOMACAO DA JUSTICA' in nome or nome.startswith('SAJPG')):return None
        if esperado is not None and pr.GetWindowThreadProcessId(raiz)[1]!=esperado:return None
        if not w.IsWindowVisible(raiz) or not w.IsWindowEnabled(raiz):return None
        base=raiz
    raiz=w.GetAncestor(base,2) or base;paginas=set()
    def ler(h,extra):
        if not w.IsWindowVisible(h) or normalizar(w.GetWindowText(h))!=normalizar(titulo):return
        atual=h;vistos=set()
        while atual and atual!=raiz and atual not in vistos:
            vistos.add(atual);e,t,d,b=w.GetWindowRect(atual)
            if d-e>=400 and b-t>=250 and 'MDICLIENT' not in w.GetClassName(atual).upper():
                paginas.add(atual);break
            atual=w.GetParent(atual)
    w.EnumChildWindows(raiz,ler,None)
    if len(paginas)>1:raise RuntimeError('Mais de uma página '+titulo+'; fechamento não enviado.')
    return next(iter(paginas)) if paginas else None

def diagnosticar(motor,motivo):
    import win32gui as w
    pagina=getattr(motor,'autos_hwnd',None);ativo=w.GetForegroundWindow()
    detalhe=motivo+' | ativo: '+str(ativo)+' '+(w.GetWindowText(ativo) if ativo else 'nenhum')
    if pagina and w.IsWindow(pagina):
        detalhe+=' | página: '+str(pagina)+' '+w.GetClassName(pagina)+' '+str(w.GetWindowRect(pagina))+' | habilitada: '+str(bool(w.IsWindowEnabled(pagina)))
    motor.log(detalhe)
    motor.supervisor.registrar(None,'navegacao',detalhe)

def retornar_autos_apos_liberacao(motor,tempo=6):
    """Devolve o foco à página conhecida antes de Alt+L; não fecha nem assina diálogos."""
    import win32gui as w
    import win32process as p
    pagina=getattr(motor,'autos_hwnd',None)
    if not pagina or not w.IsWindow(pagina):raise RuntimeError('Página dos autos não disponível após liberar.')
    raiz=w.GetAncestor(pagina,2) or pagina;pid=p.GetWindowThreadProcessId(pagina)[1]
    limite=time.monotonic()+tempo;avisou=False
    while True:
        motor.verificar()
        if not w.IsWindow(pagina) or not w.IsWindow(raiz):raise RuntimeError('A página dos autos foi fechada durante o retorno da liberação.')
        ativo=w.GetForegroundWindow()
        disponivel=(w.IsWindowVisible(pagina) and w.IsWindowEnabled(pagina) and w.IsWindowEnabled(raiz)
                    and p.GetWindowThreadProcessId(raiz)[1]==pid)
        if disponivel:
            if ativo and (w.GetAncestor(ativo,2) or ativo)==raiz and p.GetWindowThreadProcessId(ativo)[1]==pid:
                return
            if not avisou:
                motor.log('Liberação encerrada; devolver foco aos autos conhecidos antes de Limpar, sem repetir a assinatura.')
                avisou=True
            try:
                w.SetForegroundWindow(raiz)
            except Exception:
                from pywinauto import Desktop
                Desktop(backend='win32').window(handle=raiz).set_focus()
            ativo=w.GetForegroundWindow()
            if ativo and (w.GetAncestor(ativo,2) or ativo)==raiz and p.GetWindowThreadProcessId(ativo)[1]==pid:
                motor.ativar_autos()
                return
        if time.monotonic()>=limite:
            raise RuntimeError('Os autos não ficaram disponíveis após a liberação; não enviar Alt+L a outro formulário.')
        motor.aguardar(.1)
