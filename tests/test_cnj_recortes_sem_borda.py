"""OCR 1 grudado no foro: releitura dos interiores exige CNJ exato."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;n='1500001-00.2026.8.26.0090';Box=namedtuple('Box','left top width height')
def p(t,x,y,w,h=10):return dict(text=t,left=x,top=y,width=w,height=h)
base=[p('Visualização de Autos',10,19,155),dict(p('Processo D v',3,64,100),words=[p('Processo',3,64,45)]),dict(p('1500001-002026 1826.0090 00000 p',3,80,230),words=[p('1500001-002026',3,80,88),p('1826.0090',97,80,56),p('00000',160,80,40)])]
for modo in ('correto','foro_divergente','prefixo_divergente','mesmo_controle','controle_grande','outro_programa'):
 x=object.__new__(m.MotorIntegrado);x.verificar=Mock();x.log=Mock();x.pg=NS(size=lambda:(1366,768),screenshot=Mock(side_effect=lambda **kw:Image.new("RGB",(kw["region"][2],kw["region"][3]),"white")));x.observador=NS(pid_saj=42)
 pais={4:7,5:7,7:3,6:3,3:2,2:1,1:0}
 def filho(p,h):
  while h:
   h=pais[h]
   if h==p:return True
  return False
 rect={1:(0,0,1366,768),2:(0,90,1366,720),3:(0,90,1366,720),4:(0,154,94,175),5:(97,154,153,175)}
 def ponto(pt):return 6 if pt[1]<120 else 4 if pt[0]<95 or modo=='mesmo_controle' else 5
 if modo=='controle_grande':rect[4]=(0,90,1366,720)
 w=NS(GetForegroundWindow=lambda:1,WindowFromPoint=ponto,GetWindowRect=lambda h:rect[h],GetAncestor=lambda h,n:1,IsWindowVisible=lambda h:True,GetParent=lambda h:pais[h],IsChild=filho,GetWindowLong=lambda h,n:0,GetClassName=lambda h:'MDIClient' if h==2 else 'TPanel')
 leitura=[base,[p('1500002-002026' if modo=='prefixo_divergente' else '1500001-002026',0,0,80)],[p('826.0089' if modo=='foro_divergente' else '8.26.0090',0,0,50)]]
 with patch.dict(sys.modules,win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,99 if modo=='outro_programa' else 42)),pyscreeze=NS(Box=Box)),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=leitura):
  r=x.reconhecer_autos_na_tela({'processo':n})
 assert bool(r)==(modo=='correto'),(modo,r)
 if r:
  assert r[0]==3
  assert x.pg.screenshot.call_args_list[1].kwargs['region']==(2,156,90,17)
  assert x.pg.screenshot.call_args_list[2].kwargs['region']==(99,156,52,17)
print('PASSOU: foro OCR 1826.0090 relido por recortes sem bordas; 13+7 exatos confirmam contêiner; divergência, mesmo controle, alvo grande e outro programa rejeitados.')
