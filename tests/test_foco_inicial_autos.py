"""Foco e rolagem antes da leitura dos autos; confirmação pelo CNJ da raiz visível."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;Box=namedtuple('Box','left top width height');numero='1500001-00.2026.8.26.0090'
for modo in ('normal','outro_programa','bloqueado','encoberto','outra_tela','legenda_na_moldura'):
 x=object.__new__(m.MotorIntegrado);x.acoes_integradas=('peticoes','sigilo','liberacao');x.observador=NS(pid_saj=42,janela_consulta=NS(handle=1))
 x.autos_hwnd=None;x.verificar=Mock();x.aguardar=Mock();x.log=Mock();x.preparar_foco_arvore=Mock(return_value=(4,(20,290,230,680)))
 pais={4:3,6:1 if modo=='legenda_na_moldura' else 3,3:2,2:1,1:0};ret={1:(0,0,1366,768),2:(0,90,1366,720),3:(0,90,1366,720),6:(10,95,160,120),4:(20,290,230,680)}
 def filho(p,h):
  while h:
   h=pais.get(h,0)
   if h==p:return True
  return False
 def wponto(pt,modo=modo):return 99 if modo=='encoberto' else 6 if pt[1]<125 else 4
 w=NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h,modo=modo:modo!='bloqueado',GetAncestor=lambda h,n:1,GetParent=lambda h:pais[h],GetWindowRect=lambda h:ret[h],GetWindowText=lambda h,modo=modo:'Visualização de Autos' if h==6 and modo!='outra_tela' else '',GetClassName=lambda h:'TVirtualStringTree' if h==4 else 'MDIClient' if h==2 else 'TPanel',EnumChildWindows=lambda h,fn,e:[fn(i,e) for i in (3,6,4)],IsChild=filho,WindowFromPoint=wponto,PostMessage=Mock(),GetWindowLong=lambda h,n:0)
 p=NS(GetWindowThreadProcessId=lambda h,modo=modo:(1,99 if modo=='outro_programa' else 42))
 with patch.dict(sys.modules,win32gui=w,win32process=p):ok=x.focar_arvore_antes_de_confirmar_autos()
 assert ok==(modo in ('normal','legenda_na_moldura')),modo
 assert x.autos_hwnd is None
 assert w.PostMessage.call_count==int(ok)
 if ok:
  w.PostMessage.assert_called_once_with(4,0x115,6,0);x.preparar_foco_arvore.assert_called_once()
  if modo=='normal':base=(x,w,p)
# Método real de abertura, sem CNJ legível nos campos; a rolagem expõe a raiz.
x,w,p=base;x.fase='teste';x.tela_atual='fluxo';x.autos_iniciados=False;x.autos_rotulo_relativo=None;x.concluidas=[];x.pendencias_vistas=0
clock=[0.];x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
x.etapa=x.garantir_fluxo=Mock();x.tecla=Mock();x.observador.consultar_processo=Mock();x.observador.verificar_foco_consulta=Mock();x.observador.selecionar_processo=Mock()
x.reconhecer_autos_pelo_cabecalho=Mock(return_value=None);x.localizar_janela_autos=Mock(return_value=None);x.localizar=Mock(return_value=None);x.pg=NS(size=lambda:(1366,768),screenshot=Mock());w.PostMessage.reset_mock();x.preparar_foco_arvore.reset_mock()
def linha(t,l,y,wid):return dict(text=t,left=l,top=y,width=wid,height=10)
def ocr(*args,**kwargs):
 w.PostMessage.assert_called_once_with(4,0x115,6,0)
 assert x.autos_hwnd is None,'Só foco foi preparado; processo ainda deve ser conferido'
 return [linha('Visualização de Autos',10,19,155),linha('Processo D v',3,64,80),linha('1500001-002026 1826.0090 00000 p',3,80,230),linha(numero,40,220,170)]
with patch.dict(sys.modules,win32gui=w,win32process=p,pyscreeze=NS(Box=Box)),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr):
 x.consultar_fluxo_e_abrir_autos({'processo':numero})
assert x.autos_iniciados and x.autos_hwnd==3 and clock[0]<3
x.preparar_foco_arvore.assert_called_once()
print('PASSOU: clique aprovado da árvore e rolagem vêm antes do OCR; CNJ da raiz confirma autos sem campos legíveis; cache temporário não autoriza ações; outro programa, bloqueio, obstrução e outra tela rejeitados.')

y=object.__new__(m.MotorIntegrado);y.reconhecer_autos_pelo_cabecalho=Mock(return_value=None);y.reconhecer_autos_na_tela=Mock(side_effect=[None,(3,Box(3,144,40,10))]);y.focar_arvore_antes_de_confirmar_autos=Mock(return_value=True);y.log=Mock();y._exigir_reconferencia=True
y.conferir_processo_recuperado({'processo':numero},True)
y.focar_arvore_antes_de_confirmar_autos.assert_called_once();assert not y._exigir_reconferencia
print('PASSOU: legenda na moldura serve só para foco; recuperação também pode focar a árvore e só prossegue após confirmar o processo.')
