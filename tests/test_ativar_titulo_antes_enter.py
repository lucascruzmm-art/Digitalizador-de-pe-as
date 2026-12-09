"""Fluxo pedido pelo usuário: clique na legenda, Enter e confirmação da saída."""
import importlib.machinery,importlib.util,sys,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from collections import namedtuple
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('titulo1332',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
def caso(foreign=False,frame_unico=False):
 clock=[20.];estado={'ativo':1};trace=[]
 x=object.__new__(m.MotorIntegrado);x.verificar=Mock();x.pg=Mock();x.log=Mock()
 x._dispensar_pendencias=True;x._ultima_busca_dialogo_pendencias=-1
 x.localizar_titulo_pendencias_para_ativar=Mock(side_effect=[(180,44),(180,44),None])
 x.aguardar=Mock(side_effect=lambda t:clock.__setitem__(0,clock[0]+t))
 def click(*p):trace.append(('click',p));estado['ativo']=99 if foreign else (1 if frame_unico else 10)
 x.pg.click.side_effect=click;x.pg.press.side_effect=lambda t:trace.append(('tecla',t))
 gui=NS(GetForegroundWindow=lambda:estado['ativo'],WindowFromPoint=lambda p:10,
   GetAncestor=lambda h,n:1 if frame_unico and h in (1,10) else h,
   IsWindowVisible=lambda h:True,GetWindowText=lambda h:'SAJ/PG5 - Digitalização de Peças' if h==1 else 'Pendências e Prazos do Processo',GetWindow=lambda h,n:0,GetParent=lambda h:0)
 mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(7,99 if h==99 else 42))}
 return x,mods,clock,trace
for frame in (False,True):
 x,mods,clock,trace=caso(frame_unico=frame)
 with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):
  assert x.fechar_dialogo_pendencias_sem_encerrar() is True
 assert trace==[('click',(180,44)),('tecla','enter')],trace
 assert not x._fechando_dialogo_pendencias
x,mods,clock,trace=caso(foreign=True)
with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):
 try:x.ativar_titulo_pendencias_e_enviar_enter(42)
 except RuntimeError:pass
 else:raise AssertionError('Não enviar Enter em outro aplicativo')
assert trace==[('click',(180,44))]
x,mods,clock,trace=caso();x.localizar_titulo_pendencias_para_ativar=Mock(return_value=None)
with patch.dict(sys.modules,mods):assert x.ativar_titulo_pendencias_e_enviar_enter(42) is None
assert not trace
x,mods,clock,trace=caso();x.localizar_titulo_pendencias_para_ativar=Mock(return_value=(180,44))
with patch.dict(sys.modules,mods),patch.object(m.principal.time,'monotonic',side_effect=lambda:clock[0]):
 assert x.ativar_titulo_pendencias_e_enviar_enter(42) is False
assert trace==[('click',(180,44)),('tecla','enter')]
assert x._enter_apos_ativar_titulo
# Teste de reconhecimento usando o recorte real distribuído, em barra mais estreita.
import cv2,numpy as np
Box=namedtuple('Box','left top width height')
class NaoEncontrada(Exception):pass
source=m.principal.IMAGENS/'pendencias.png'
with tempfile.TemporaryDirectory() as tmp:
 pasta=Path(tmp);(pasta/'pendencias.png').write_bytes(source.read_bytes())
 ref=Image.open(source).convert('RGB');texto=ref.crop((2,10,177,25))
 tela=Image.new('RGB',(600,260),'white');barra=Image.new('RGB',(388,32),'#333333');tela.paste(barra,(65,27));tela.paste(texto,(70,30))
 capturas=[]
 def encontrar(referencia,confidence):
  capturas.append(referencia.size)
  mapa=cv2.matchTemplate(np.array(tela),np.array(referencia),cv2.TM_SQDIFF_NORMED)
  v,_,pt,_=cv2.minMaxLoc(mapa)
  return iter([Box(pt[0],pt[1],referencia.width,referencia.height)]) if v<.00001 else iter([])
 x=object.__new__(m.MotorIntegrado);x.pg=NS(locateAllOnScreen=encontrar,ImageNotFoundException=NaoEncontrada)
 with patch.object(m.principal,'IMAGENS',pasta),patch.dict(sys.modules,{'pyscreeze':NS(ImageNotFoundException=NaoEncontrada)}):
  ponto=x.localizar_titulo_pendencias_para_ativar()
 assert ponto==(157,37) and all(w<250 for w,h in capturas),(ponto,capturas)
 # Duas ocorrências separadas não podem selecionar um título arbitrariamente.
 x.pg.locateAllOnScreen=lambda *a,**k:iter([Box(20,20,180,16),Box(350,180,180,16)])
 with patch.object(m.principal,'IMAGENS',pasta),patch.dict(sys.modules,{'pyscreeze':NS(ImageNotFoundException=NaoEncontrada)}):
  try:x.localizar_titulo_pendencias_para_ativar()
  except RuntimeError:pass
  else:raise AssertionError('Dois títulos reais devem interromper')
print('PASSOU: clique no título antes de Enter, modal ou painel desenhado no SAJ/PG5, fechamento confirmado, outro aplicativo bloqueado, Enter único e referência real em barra de largura diferente.')
