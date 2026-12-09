"""Diálogo tardio é dispensado com Enter; não seleciona nem encerra pendências."""
import importlib.machinery,importlib.util,sys,threading
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado1330_pendencias',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
def caso(titulo='Pendências e Prazos do Processo',saj=True,duplicado=False):
    aberto={10:True,20:duplicado}; x=object.__new__(m.MotorIntegrado)
    x.parar=threading.Event();x.pg=Mock();x.pg.FailSafeException=type('FailSafeException',(Exception,),{})
    x.ativar_titulo_pendencias_e_enviar_enter=Mock(return_value=None);x._dispensar_pendencias=True;x._ultima_busca_dialogo_pendencias=-1
    x._limite_recuperacao=None;x.monitorar_pendencias=False;x.verificando_pendencia=False
    x.registro_corrente={'processo':'1506296-66.2022.8.26.0090'};x.acoes_integradas=('juntada',)
    x.foco_da_janela=Mock(return_value=10);x.log=Mock();x.aguardar=Mock();x.localizar=Mock(return_value=None);x.pg.press.side_effect=lambda k:aberto.update({10:False})
    nomes={10:titulo,20:titulo,1:'Sistema de Automação da Justiça - Primeiro Grau' if saj else 'Outro aplicativo'}
    gui=NS(GetGUIThreadInfo=lambda thread:{'hwndFocus':10},GetForegroundWindow=lambda:10,IsWindowVisible=lambda h:aberto.get(h,True),
        GetWindowText=lambda h:nomes[h],GetWindow=lambda h,n:1 if h==10 else 0,GetParent=lambda h:0,
        EnumChildWindows=lambda h,func,extra:func(20,None) if duplicado else None,
        GetWindowRect=lambda h:(100,100,600,400),IsWindowEnabled=lambda h:True,
        WindowFromPoint=lambda p:10,IsChild=lambda pai,filho:False,IsWindow=lambda h:aberto.get(h,False))
    mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42))}
    return x,mods
x,mods=caso()
with patch.dict(sys.modules,mods):x.verificar()
x.pg.press.assert_called_once_with('enter');x.pg.click.assert_called_once_with(350,116);x.pg.hotkey.assert_not_called()
for titulo,saj,duplicado in [('Salvar documento',True,False),('Pendências e Prazos do Processo',False,False),('Pendências e Prazos do Processo',True,True)]:
    x,mods=caso(titulo,saj,duplicado)
    with patch.dict(sys.modules,mods):x.verificar()
    x.pg.press.assert_not_called()
x,mods=caso();x._dispensar_pendencias=False
with patch.dict(sys.modules,mods):x.verificar()
x.pg.press.assert_not_called()
x,mods=caso();x.parar.set()
with patch.dict(sys.modules,mods):
    try:x.verificar()
    except m.principal.ParadaSolicitada:pass
    else:raise AssertionError('Parada deve ser respeitada antes de Enter')
x.pg.press.assert_not_called()
# O monitor fica desativado no fluxo selecionado de Encerrar pendência.
x,mods=caso();x.processo_integrado=Mock(side_effect=lambda r,a:None)
x.resumos_acoes={};x.processo({},('juntada','transicao'))
assert not x._dispensar_pendencias
x.processo_integrado=Mock(side_effect=RuntimeError('falha durante a juntada'))
try:x.processo({},('juntada',))
except RuntimeError:pass
assert not x._dispensar_pendencias and x.registro_corrente is None
print('PASSOU: Clique no título e Enter em diálogo tardio, sem caixas/Alt+C; preserva transição selecionada, outras janelas/aplicativos, ambiguidade, parada e limpeza do monitor após erro.')
