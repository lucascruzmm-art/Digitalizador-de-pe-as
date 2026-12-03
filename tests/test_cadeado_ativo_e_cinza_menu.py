"""Cadeados ativo e cinza têm a mesma forma: correlação sozinha não basta."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
import cv2
from PIL import Image,ImageDraw
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_cinza_menu',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
def botao(cor,bg=(218,218,218)):
    img=Image.new('RGB',(30,20),bg);d=ImageDraw.Draw(img)
    d.arc((6,2,14,13),180,360,fill=cor,width=2)
    d.rectangle((5,8,15,17),outline=cor,width=1)
    d.line((21,10,23,12,25,10),fill=cor,width=1)
    return img
ref=botao((0,0,0));inativo=botao((170,170,170))
x=object.__new__(m.MotorIntegrado);x.log=x.verificar=x.aguardar=Mock()
mods={'pyscreeze':NS(Box=Box)}
regiao=(258,485,180,65)
for ordem,esperado in (((inativo,ref),70),((ref,inativo),20),((inativo,botao((0,0,0),(173,216,230))),70)):
    tela=Image.new('RGB',(180,65),(218,218,218));tela.paste(ordem[0],(20,8));tela.paste(ordem[1],(70,8))
    x.pg=NS(screenshot=Mock(return_value=tela))
    with patch.dict(sys.modules,mods),patch.object(m.principal,'carregar_referencia',return_value=ref):
        caixa=x.localizar_cadeado_no_menu(regiao,tempo=0)
    assert caixa==Box(258+esperado,493,30,20),caixa
# Dois cinzas não viram ativo; dois ativos não são resolvidos escolhendo o primeiro.
for imagens,frase in (((inativo,inativo),'não foi confirmado'),((ref,ref),'Mais de um cadeado realmente ativo')):
    tela=Image.new('RGB',(180,65),(218,218,218));tela.paste(imagens[0],(20,8));tela.paste(imagens[1],(70,8))
    x.pg.screenshot.return_value=tela
    with patch.dict(sys.modules,mods),patch.object(m.principal,'carregar_referencia',return_value=ref):
        try:x.localizar_cadeado_no_menu(regiao,tempo=0)
        except RuntimeError as exc:assert frase in str(exc),str(exc)
        else:raise AssertionError(frase)
# Mesmo que a seta permaneça preta no botão cinza, analisar o corpo do cadeado.
cinza_seta_preta=inativo.copy();ImageDraw.Draw(cinza_seta_preta).line((21,10,23,12,25,10),fill='black',width=1)
tela=Image.new('RGB',(180,65),(218,218,218));tela.paste(cinza_seta_preta,(20,8));x.pg.screenshot.return_value=tela
with patch.dict(sys.modules,mods),patch.object(m.principal,'carregar_referencia',return_value=ref):
    try:x.localizar_cadeado_no_menu(regiao,tempo=0)
    except RuntimeError:pass
    else:raise AssertionError('Seta preta não torna o cadeado cinza ativo')
# Janela popup nativa delimita a busca e exclui as barras de fundo.
x.autos_hwnd=3
ret={1:(0,0,1366,768),3:(0,90,1366,720),9:(258,485,438,550),99:(200,400,400,470)}
gui=NS(IsWindowVisible=lambda h:True,GetClassName=lambda h:'TTBXPopupWindow' if h in (9,99) else 'TPanel',
       GetWindowLong=lambda h,i:0x80000000 if h in (9,99) else 0,GetWindowRect=lambda h:ret[h],
       GetAncestor=lambda h,f:1,EnumWindows=lambda cb,e:[cb(h,e) for h in (1,9,99)],EnumChildWindows=lambda r,cb,e:cb(9,e))
pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}):
    assert x.regiao_popup_sigilo(Box(229,484,13,16),(0,284,600,400))==regiao
print('PASSOU: correlação de cadeados iguais com ativo/cinza, ordens invertidas e hover; só o ativo escuro é aceito; dois cinzas/ativos e seta preta isolada bloqueiam; popup nativo exclui barras de fundo.')
