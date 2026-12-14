"""Reproduz o texto diagnosticado no log: borda lida como 1 e apenso no OCR."""
import sys,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from collections import namedtuple
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;numero='1500001-00.2026.8.26.0090'
def p(t,x,y,w,h=10):return dict(text=t,left=x,top=y,width=w,height=h)
words=[p('1500001-002026',3,80,88),p('1',93,80,3,12),p('826.0090',100,80,50),p('100000',157,80,40),p('p',210,80,8)]
base=[p('Visualização de Autos',10,19,150),dict(p('Processo D v',3,64,100),words=[p('Processo',3,64,45),p('D',80,64,8)]),dict(p('1500001-002026 1 826.0090 100000 p',3,80,230),words=words)]
Box=namedtuple('Box','left top width height')
with patch.dict(sys.modules,pyscreeze=NS(Box=Box)):
 assert m.reconhecer_autos_visiveis(base,numero)==Box(3,144,40,10)
 sem_rotulo=copy.deepcopy(base);sem_rotulo[1]['words'][0]['text']='Pr0cesso';assert m.reconhecer_autos_visiveis(sem_rotulo,numero)
 for indice,texto in [(0,'1500002-002026'),(2,'826.0089'),(1,'7')]:
  divergente=copy.deepcopy(base);divergente[2]['words'][indice]['text']=texto
  assert m.reconhecer_autos_visiveis(divergente,numero) is None,(indice,texto)
 largo=copy.deepcopy(base);largo[2]['words'][1]['width']=10;assert m.reconhecer_autos_visiveis(largo,numero) is None
 afastado=copy.deepcopy(base);afastado[2]['words'][2]['left']=180;assert m.reconhecer_autos_visiveis(afastado,numero) is None
print('PASSOU: borda estreita 1 entre campos e apenso extra não entram no CNJ; rótulo ruim aceito com número exato; número/foro divergentes, dígito extra 7, 1 largo e campos afastados rejeitados.')
from unittest.mock import Mock
x=object.__new__(m.MotorIntegrado);clock=[0.]
x.verificar=x.log=x.etapa=x.garantir_fluxo=Mock();x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
x.tecla=Mock();x.acoes_integradas=('peticoes','sigilo','liberacao');x.concluidas=[];x.pendencias_vistas=0;x.tela_atual='fluxo'
x.autos_iniciados=False;x.autos_hwnd=None;x.autos_rotulo_relativo=None
x.reconhecer_autos_pelo_cabecalho=Mock(return_value=None);x.localizar_janela_autos=Mock(return_value=None);x.localizar_rotulo_processo=Mock(return_value=None);x.localizar=Mock(return_value=None)
x.observador=NS(pid_saj=42,consultar_processo=Mock(),verificar_foco_consulta=Mock(),selecionar_processo=Mock());x.pg=NS(size=lambda:(1366,768),screenshot=Mock())
pais={4:7,7:3,6:3,3:2,2:1,1:0}
def filho(p,h):
 while h:
  h=pais[h]
  if h==p:return True
 return False
w=NS(GetWindowLong=lambda h,n:0,GetClassName=lambda h:'MDIClient' if h==2 else 'TPanel',GetWindowText=lambda h:'Visualização de Autos' if h==6 else 'Sistema de Automação da Justiça' if h==1 else '',GetForegroundWindow=lambda:1,WindowFromPoint=lambda p:6 if p[1]<120 else 4,GetAncestor=lambda h,n:1,GetParent=lambda h:pais[h],IsChild=filho,GetWindowRect=lambda h:(0,90,1366,720))
with patch.dict(sys.modules,win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,42)),pyscreeze=NS(Box=Box)),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'ler_arvore_com_ocr_windows',return_value=base):
 x.consultar_fluxo_e_abrir_autos({'processo':numero})
assert x.autos_iniciados and x.autos_hwnd==3
x.tecla.assert_called_once_with('f12',pausa=0)
assert clock[0]<3,clock
print('PASSOU: método real de F12 com OCR do cenário diagnosticado confirma autos/contêiner após espera inicial, sem timeout de 20 segundos nem repetir F12.')
