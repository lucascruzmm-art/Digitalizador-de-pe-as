"""Barra VCL irmã ou hit-test do painel pai não equivale a outra janela encobrindo."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_barra_irma',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
for caso in ('irma','painel_pai','carregando','recriada','toolbar','outra_pagina','outro_programa','barra_inferior','sem_barra_pai'):
    x=object.__new__(m.MotorIntegrado);x.autos_hwnd=3;x.verificar=x.log=Mock();clock=[0.]
    x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t);x.pg=NS(click=Mock())
    x.identificar_arvore_superior=Mock(return_value=(20,(0,281,228,494)))
    if caso=='recriada':x.identificar_arvore_superior.side_effect=lambda:(22 if clock[0]>=.1 else 20,(0,281,228,494))
    alvo={'recriada':22,'irma':30,'painel_pai':3,'carregando':30,'toolbar':40,'outra_pagina':60,'outro_programa':90,'barra_inferior':31,'sem_barra_pai':3}[caso]
    ret={22:(0,281,228,494),20:(0,281,228,494),3:(0,90,1366,720),30:(211,281,228,494),31:(211,518,228,620),40:(211,281,250,494),60:(211,281,228,494),90:(211,281,228,494)}
    gui=NS(IsWindow=lambda h:True,GetForegroundWindow=lambda:1,WindowFromPoint=lambda p:alvo,
           GetWindowRect=lambda h:ret[h],GetAncestor=lambda h,f:99 if h==90 else 9 if h==60 else 1,
           GetWindowLong=lambda h,i:0 if caso=='sem_barra_pai' else 0x00200000,
           IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:clock[0]>=.3 if h==20 and caso=='carregando' else True,
           GetClassName=lambda h:'TScrollBar' if h in (30,31,60,90) else 'TTBXToolbar' if h==40 else 'TVirtualStringTree' if h==22 else 'TPanel',
           IsChild=lambda p,c:p==3 and c in (20,22,30,31,40,60))
    pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==90 else 42))
    dados=dict(sem_rolagem=False,rect=(211,281,228,494),thumb_top=40,thumb_bottom=70,estado=0)
    with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m.principal,'ler_barra_vertical',return_value=dados):
        if caso in ('irma','painel_pai','carregando','recriada'):
            x.preparar_foco_arvore();x.pg.click.assert_called_once_with(219,336)
            assert not x._arvore_pendente
            if caso=='carregando':assert clock[0]>=.3
        else:
            try:x.preparar_foco_arvore()
            except RuntimeError as exc:assert 'encoberto' in str(exc)
            else:raise AssertionError(caso)
            x.pg.click.assert_not_called();assert x._arvore_pendente
            assert clock[0]>=2
print('PASSOU: ScrollBar irmã e painel pai aceitos na barra confirmada; árvore em carregamento é aguardada; toolbar, popup, outro programa, painel inferior e clique de texto encoberto permanecem bloqueados.')
