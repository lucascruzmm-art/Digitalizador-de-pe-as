import sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;numero='15000010020268260090'
for modo in ('tres_campos','inteiro','divergente','outro_programa','encoberto','outra_tela'):
 x=object.__new__(m.MotorIntegrado);x.verificar=Mock();x.log=Mock();x.observador=NS(pid_saj=42)
 nomes={1:'Sistema de Automação da Justiça - Primeiro Grau',2:'Visualização de Autos',3:'Visualização de Autos',4:numero[:9],5:numero[9:13],6:numero[13:]}
 rect={1:(0,0,1366,768),2:(0,90,1366,700),3:(0,95,160,120),4:(10,140,100,160),5:(110,140,170,160),6:(180,140,260,160)}
 if modo=='inteiro':nomes[4]=numero;nomes[5]=nomes[6]=''
 if modo=='divergente':nomes[6]=numero[13:-1]+'1'
 if modo=='outra_tela':nomes[2]=nomes[3]='Outra tela'
 pais={1:0,2:1,3:2,4:2,5:2,6:2}
 def filho(p,h):
  while h:
   h=pais.get(h,0)
   if h==p:return True
  return False
 def ponto(pt):
  if modo=='encoberto':return 99
  for h in (4,5,6,3,2,1):
   e,t,d,b=rect[h]
   if e<=pt[0]<d and t<=pt[1]<b:return h
  return 0
 w=NS(GetClassName=lambda h:"STATIC",GetForegroundWindow=lambda:1,GetAncestor=lambda h,n:1,IsWindowVisible=lambda h:True,GetWindowText=lambda h:nomes[h],GetWindowRect=lambda h:rect[h],EnumChildWindows=lambda h,fn,e:[fn(i,e) for i in (2,3,4,5,6)],WindowFromPoint=ponto,IsChild=filho,GetParent=lambda h:pais[h],IsWindowEnabled=lambda h:True)
 p=NS(GetWindowThreadProcessId=lambda h:(1,99 if modo=='outro_programa' else 42))
 with patch.dict(sys.modules,win32gui=w,win32process=p,pyscreeze=NS(Box=namedtuple("Box","left top width height"))):r=x.reconhecer_autos_pelo_cabecalho({'processo':numero})
 assert bool(r)==(modo in ('tres_campos','inteiro')),(modo,r)
 if r:assert r[0]==2
print('PASSOU: cabeçalho nativo em 3 campos ou inteiro; número divergente, outro programa, obstrução e outra tela rejeitados.')
