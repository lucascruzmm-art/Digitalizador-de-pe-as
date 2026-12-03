"""Texto nativo independe do azul; foco nativo ou clique na barra realmente identificada."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_foco_cronologica',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
x=object.__new__(m.MotorIntegrado);x.autos_hwnd=3;x.observador=NS(pid_saj=42)
x.verificar=x.log=Mock();x.saj_disponivel=Mock(return_value=True)
x.pg=NS(click=Mock());estado={'foco':10,'ativo':1}
gui=NS(GetForegroundWindow=lambda:estado['ativo'],GetAncestor=lambda h,f:1,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:True,
       GetWindowText=lambda h:'Exibir em ordem cronológica' if h==10 else '',GetWindowRect=lambda h:(10,257,227,279),
       IsChild=lambda p,c:(p,c) in ((3,10),(10,11)),EnumChildWindows=lambda r,cb,e:cb(10,e),GetGUIThreadInfo=lambda t:dict(hwndFocus=estado['foco']))
pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
ctl=NS(handle=20,class_name=lambda:'TVirtualStringTree',rectangle=lambda:NS(left=0,top=281,right=228,bottom=494),
       is_visible=lambda:True,is_enabled=lambda:True,has_style=lambda s:True)
mods={'win32gui':gui,'win32process':pids,'pyscreeze':NS(Box=Box),'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *p:ctl))}
with patch.dict(sys.modules,mods):
    box=x.localizar_barra_cronologica_nativa((0,90,500,678),Image.new('RGB',(188,17)))
    assert box==Box(13,259,188,17)
    ctl.set_keyboard_focus=Mock(side_effect=lambda:estado.update(foco=20))
    x.focar_arvore_apos_cronologica(box)
    ctl.set_keyboard_focus.assert_called_once();x.pg.click.assert_not_called()
    # Se não conseguir transferir o foco, usar o polegar da barra nativa.
    estado['foco']=11 # Foco em filho do ComboBox.
    ctl.set_keyboard_focus=Mock(side_effect=RuntimeError('Foco não transferido'))
    with patch.object(m.principal,'ler_barra_vertical',return_value={'sem_rolagem':False,'rect':(210,281,228,478)}),patch.object(m.principal,'pontos_arraste',return_value=((218,340),(218,460))):
        x.focar_arvore_apos_cronologica(box)
    x.pg.click.assert_called_once_with(218,340)
    # Barra que não pertence à árvore e janela indisponível nunca recebem clique.
    x.pg.click.reset_mock();estado['foco']=10
    with patch.object(m.principal,'ler_barra_vertical',return_value={'sem_rolagem':False,'rect':(800,281,820,478)}):
        x.focar_arvore_apos_cronologica(box)
    x.pg.click.assert_not_called()
    x.saj_disponivel.return_value=False;x.focar_arvore_apos_cronologica(box)
    x.pg.click.assert_not_called()
    estado['ativo']=99
    assert x.localizar_barra_cronologica_nativa((0,90,500,678),Image.new('RGB',(188,17))) is None
print('PASSOU: título nativo sem depender de cor, foco ComboBox/filho → árvore; alternativa de clique no polegar validado; barra alheia e janela indisponível não recebem clique; sem teclas de ordenação.')
