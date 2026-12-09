"""Reproduz barra interna pequena, foco externo e Enter que não fecha o modal."""
import importlib.machinery,importlib.util,sys,threading
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('dialogo1331',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
def caso(titulo='Pendências e Prazos do Processo',foco=11,enter_fecha=False,fechar=True,encoberto=False,desenhado=False,confirmar_habilitado=False):
    clock=[20.];aberto=[True]
    nomes={1:'Sistema de Automação da Justiça - Primeiro Grau',10:'',11:titulo if not desenhado else '',12:'&Fechar' if fechar else 'Confirmar',13:'Confirmar',14:'Analisar juntada automática',2:'Outra janela'}
    pais={10:1,11:10,12:10,13:10,14:10}
    rects={1:(0,0,1200,800),10:(300,200,800,500),11:(300,200,800,232),12:(470,450,550,480),13:(350,450,450,480),14:(330,280,700,320)}
    def enum(h,func,dado):
        for x in ({1:[10,11,12,13,14],10:[11,12,13,14]}.get(h,[])):func(x,None)
    def hit(p):
        if 470<=p[0]<=550 and 450<=p[1]<=480:return 2 if encoberto else 12
        return 11
    def filho(p,h):return h in {1:(10,11,12,13,14),10:(11,12,13,14)}.get(p,())
    gui=NS(GetForegroundWindow=lambda:1,IsWindowVisible=lambda h:aberto[0] if h in (10,11,12,13,14) else True,
      IsWindowEnabled=lambda h:h!=13 or confirmar_habilitado,GetWindowText=lambda h:nomes[h],GetWindow=lambda h,n:0,GetParent=lambda h:pais.get(h,0),
      EnumChildWindows=enum,GetWindowRect=lambda h:rects[h],WindowFromPoint=hit,IsChild=filho,
      IsWindow=lambda h:aberto[0] if h==10 else True,GetGUIThreadInfo=lambda thread:{'hwndFocus':foco},
      GetClassName=lambda h:'TButton' if h in (12,13) else 'TCheckBox' if h==14 else 'TPanel')
    x=object.__new__(m.MotorIntegrado);x.parar=threading.Event();x.pg=Mock();x.pg.FailSafeException=type('FailSafe',(Exception,),{})
    x.ativar_titulo_pendencias_e_enviar_enter=Mock(return_value=None);x._dispensar_pendencias=True;x._ultima_busca_dialogo_pendencias=-1;x._limite_recuperacao=None
    x.monitorar_pendencias=False;x.verificando_pendencia=False;x.acoes_integradas=('juntada',);x.registro_corrente={}
    x.foco_da_janela=Mock(return_value=foco);x.log=Mock();x.aguardar=Mock(side_effect=lambda t:clock.__setitem__(0,clock[0]+t))
    x.pg.press.side_effect=lambda k:aberto.__setitem__(0,False) if enter_fecha else None
    x.pg.click.side_effect=lambda *p:aberto.__setitem__(0,False) if p==(510,465) else None
    x.localizar=Mock(return_value=NS(left=300,top=200,width=300,height=32) if desenhado else None)
    mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(7,42 if h!=2 else 99))}
    return x,mods,clock
for titulo in ('Pendências e Prazos do Processo','Pendências Prazos do Processo'):
    x,mods,clock=caso(titulo,enter_fecha=True)
    with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):x.verificar()
    x.pg.press.assert_called_once_with('enter');x.pg.click.assert_called_once_with(550,216)
x,mods,clock=caso()
with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):x.verificar()
x.pg.press.assert_called_once_with('enter');assert [c.args for c in x.pg.click.call_args_list]==[(550,216),(510,465)];x.pg.hotkey.assert_not_called()
x,mods,clock=caso(foco=1)
with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):x.verificar()
x.pg.press.assert_not_called();assert [c.args for c in x.pg.click.call_args_list]==[(550,216),(510,465)]
x,mods,clock=caso(desenhado=True,enter_fecha=True)
with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):x.verificar()
x.localizar.assert_called_once_with('pendencias',tempo=0,opcional=True);x.pg.press.assert_called_once_with('enter')
x,mods,clock=caso(confirmar_habilitado=True)
with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):x.verificar()
x.pg.press.assert_not_called();assert [c.args for c in x.pg.click.call_args_list]==[(550,216),(510,465)]
for kw in ({'foco':1,'fechar':False},{'foco':1,'encoberto':True}):
    x,mods,clock=caso(**kw)
    with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):
        try:x.verificar()
        except RuntimeError:pass
        else:raise AssertionError('Não pode clicar em Confirmar nem em botão encoberto')
    x.pg.press.assert_not_called();x.pg.click.assert_called_once_with(550,216)
print('PASSOU: legenda em barra de 32 px, títulos com/sem e, Enter ignorado → só Fechar, foco externo sem Enter, legenda por imagem existente, Confirmar e botão encoberto bloqueados.')
